import json
import logging
import smtplib
import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from pathlib import Path

from playwright.async_api import async_playwright, Browser, Page

from .config import ImmoScoutConfig, SmtpConfig
from .telegram_listener import Listing

logger = logging.getLogger(__name__)

COOKIES_PATH = Path(__file__).parent.parent / "playwright-cookies.json"
APPLY_TIMEOUT = 30_000  # 30 seconds


class ImmoScoutApplier:
    """Handles applying to ImmoScout24 listings via browser automation."""

    def __init__(self, config: ImmoScoutConfig):
        self.config = config
        self._browser: Browser | None = None

    async def apply(
        self,
        listing: Listing,
        message: str,
        one_pager_path: str,
    ) -> bool:
        """Apply to a listing via ImmoScout24 contact form.

        Returns True if application was sent successfully.
        """
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            context = await browser.new_context()

            # Load saved cookies if available
            if COOKIES_PATH.exists():
                cookies = json.loads(COOKIES_PATH.read_text())
                await context.add_cookies(cookies)

            page = await context.new_page()

            try:
                # Ensure we're logged in
                await self._ensure_logged_in(page)

                # Navigate to listing
                logger.info("Navigating to listing: %s", listing.url)
                await page.goto(listing.url, wait_until="domcontentloaded")
                await page.wait_for_timeout(2000)

                # Look for contact / message button
                contact_btn = await self._find_contact_button(page)
                if not contact_btn:
                    logger.warning("No contact button found for %s", listing.expose_id)
                    return False

                await contact_btn.click()
                await page.wait_for_timeout(2000)

                # Fill in the message
                message_field = page.locator(
                    'textarea[name="message"], '
                    'textarea[id*="message"], '
                    'textarea[data-testid*="message"], '
                    "textarea"
                ).first
                await message_field.fill(message)

                # Try to attach one-pager PDF
                file_input = page.locator('input[type="file"]').first
                if await file_input.count() > 0:
                    await file_input.set_input_files(one_pager_path)
                    logger.info("Attached one-pager PDF")
                else:
                    logger.info("No file upload field found, skipping attachment")

                # Submit the form
                submit_btn = page.locator(
                    'button[type="submit"], '
                    'button:has-text("Senden"), '
                    'button:has-text("Nachricht senden"), '
                    'input[type="submit"]'
                ).first
                await submit_btn.click()
                await page.wait_for_timeout(3000)

                # Check for CAPTCHA
                if await self._has_captcha(page):
                    logger.warning(
                        "CAPTCHA detected for %s — manual intervention needed",
                        listing.expose_id,
                    )
                    return False

                # Save cookies for next time
                cookies = await context.cookies()
                COOKIES_PATH.write_text(json.dumps(cookies))

                logger.info("Successfully applied to %s", listing.expose_id)
                return True

            except Exception as e:
                logger.error("Failed to apply to %s: %s", listing.expose_id, e)
                return False

            finally:
                await browser.close()

    async def _ensure_logged_in(self, page: Page) -> None:
        """Check if logged in, log in if not."""
        await page.goto(
            "https://www.immobilienscout24.de/meinkonto/overview",
            wait_until="domcontentloaded",
        )
        await page.wait_for_timeout(2000)

        # If redirected to login page
        if "sso" in page.url or "login" in page.url or "anmelden" in page.url.lower():
            logger.info("Not logged in, performing login...")
            await self._login(page)

    async def _login(self, page: Page) -> None:
        """Perform ImmoScout24 login."""
        # Navigate to login page
        await page.goto(
            "https://sso.immobilienscout24.de/sso/login",
            wait_until="domcontentloaded",
        )
        await page.wait_for_timeout(2000)

        # Fill email
        email_field = page.locator('#username, input[name="username"], input[type="email"]').first
        await email_field.fill(self.config.email)

        # Click submit/next
        submit_btn = page.locator('button[type="submit"], #submit').first
        await submit_btn.click()
        await page.wait_for_timeout(2000)

        # Fill password
        password_field = page.locator('#password, input[name="password"], input[type="password"]').first
        await password_field.fill(self.config.password)

        # Submit login
        submit_btn = page.locator('button[type="submit"], #loginOrRegistration').first
        await submit_btn.click()
        await page.wait_for_timeout(3000)

        if "sso" not in page.url:
            logger.info("Login successful")
        else:
            logger.warning("Login may have failed — still on SSO page")

    async def _find_contact_button(self, page: Page):
        """Find the contact/message button on a listing page."""
        selectors = [
            'button:has-text("Nachricht schreiben")',
            'a:has-text("Nachricht schreiben")',
            'button:has-text("Kontaktieren")',
            'a:has-text("Kontaktieren")',
            '[data-testid="contactform-open"]',
            'button:has-text("Anbieter kontaktieren")',
        ]
        for selector in selectors:
            btn = page.locator(selector).first
            if await btn.count() > 0:
                return btn
        return None

    async def _has_captcha(self, page: Page) -> bool:
        """Check if a CAPTCHA is present on the page."""
        captcha_selectors = [
            "iframe[src*='captcha']",
            "iframe[src*='recaptcha']",
            ".g-recaptcha",
            "#captcha",
        ]
        for selector in captcha_selectors:
            if await page.locator(selector).count() > 0:
                return True
        return False


def send_email_application(
    listing: Listing,
    message: str,
    one_pager_path: str,
    recipient_email: str,
    smtp_config: SmtpConfig,
    profile_email: str,
) -> bool:
    """Send application via email as a fallback."""
    try:
        msg = MIMEMultipart()
        msg["From"] = profile_email
        msg["To"] = recipient_email
        msg["Subject"] = f"Bewerbung: {listing.title[:60]} — {listing.location}"

        msg.attach(MIMEText(message, "plain", "utf-8"))

        # Attach one-pager
        with open(one_pager_path, "rb") as f:
            pdf_attachment = MIMEApplication(f.read(), _subtype="pdf")
            pdf_attachment.add_header(
                "Content-Disposition",
                "attachment",
                filename=f"Bewerbermappe_{listing.expose_id}.pdf",
            )
            msg.attach(pdf_attachment)

        with smtplib.SMTP(smtp_config.host, smtp_config.port) as server:
            server.starttls()
            server.login(smtp_config.email, smtp_config.password)
            server.send_message(msg)

        logger.info("Email application sent to %s for %s", recipient_email, listing.expose_id)
        return True

    except Exception as e:
        logger.error("Failed to send email for %s: %s", listing.expose_id, e)
        return False
