# Tracking links: know where every visitor comes from

Always share the site with the link for that place. Google Analytics then shows the source by name.
Where to see it: Google Analytics → Reports → Acquisition → Traffic acquisition → change the first column to **Session source / medium** (or **Session campaign**).

Without a tagged link:
- WhatsApp, Instagram DMs, Messages, email apps and QR codes usually show up as **(direct)**.
- LinkedIn and Substack only show as "linkedin.com" or "substack.com", with no detail on which post.

## Fixed places (set once)
| Where | Link |
|---|---|
| LinkedIn company page (Website field) | https://www.theclarity-protocol.com/?utm_source=linkedin&utm_medium=social&utm_campaign=company_page |
| Your LinkedIn profile (Contact info / Featured) | https://www.theclarity-protocol.com/?utm_source=linkedin&utm_medium=social&utm_campaign=pia_profile |
| Substack profile / About page | https://www.theclarity-protocol.com/?utm_source=substack&utm_medium=referral&utm_campaign=profile |
| Email signature | https://www.theclarity-protocol.com/?utm_source=email&utm_medium=signature&utm_campaign=pia_signature |
| Instagram bio | https://www.theclarity-protocol.com/?utm_source=instagram&utm_medium=social&utm_campaign=bio |

## Every time you share
| Where | Link |
|---|---|
| LinkedIn post | https://www.theclarity-protocol.com/?utm_source=linkedin&utm_medium=social&utm_campaign=post |
| LinkedIn comment / DM | https://www.theclarity-protocol.com/?utm_source=linkedin&utm_medium=dm&utm_campaign=message |
| Substack article (inside the text) | https://www.theclarity-protocol.com/?utm_source=substack&utm_medium=newsletter&utm_campaign=article |
| WhatsApp (chat or status) | https://www.theclarity-protocol.com/?utm_source=whatsapp&utm_medium=messaging&utm_campaign=share |
| Instagram story | https://www.theclarity-protocol.com/?utm_source=instagram&utm_medium=social&utm_campaign=story |
| Email to a person | https://www.theclarity-protocol.com/?utm_source=email&utm_medium=email&utm_campaign=personal |
| QR code (print, book, cards) | https://www.theclarity-protocol.com/?utm_source=qr&utm_medium=print&utm_campaign=qr_code |

## Straight to the book page
Swap `/?` for `/book.html?`. Example for WhatsApp:
https://www.theclarity-protocol.com/book.html?utm_source=whatsapp&utm_medium=messaging&utm_campaign=share

## Optional extra detail
To tell two LinkedIn posts apart, change only the campaign name, for example `utm_campaign=post_omega3` or `utm_campaign=post_launch`. Use lowercase with no spaces.

## Notes
- If someone forwards your WhatsApp link, the tag goes with it, so that visit still counts as WhatsApp.
- "(direct)" = someone typed the address, used a bookmark, or used a link without a tag.
- Only visitors who accept cookies are counted. That's the law in the UK/EU, so the numbers are lower than real visits.
