# NovaDesk SaaS — Help Center & FAQ

## Account & Billing

**How do I upgrade my plan?**
Go to Settings → Billing → Upgrade Plan. Choose from Starter ($29/mo), Pro ($79/mo), or Enterprise (custom). Changes take effect immediately and you are billed a prorated amount for the rest of the billing cycle.

**How do I cancel my subscription?**
Go to Settings → Billing → Cancel Subscription. You can cancel anytime. Your account stays active until the end of your current billing period. We do not offer refunds for partial months.

**Can I get a refund?**
We offer a 14-day money-back guarantee for new accounts only. If you are within your first 14 days, contact support@novadesk.com and we will process a full refund within 3–5 business days. After 14 days, refunds are not available.

**How do I update my payment method?**
Go to Settings → Billing → Payment Methods. You can add a new card and set it as default. Old cards can be removed once a new default is set.

**Where can I find my invoices?**
All invoices are in Settings → Billing → Invoice History. You can download PDF copies for each billing cycle.

**What happens if my payment fails?**
We retry failed payments 3 times over 7 days. You will receive an email notification each time. If all retries fail, your account is downgraded to the free tier and your data is preserved for 30 days.

---

## Getting Started

**How do I invite team members?**
Go to Settings → Team → Invite Members. Enter their email addresses and assign a role: Admin, Member, or Viewer. They will receive an invitation email valid for 48 hours.

**What is the difference between Admin and Member roles?**
Admins can manage billing, invite/remove members, and change workspace settings. Members can create and manage projects but cannot access billing or remove other members. Viewers can only read content.

**How do I connect my first integration?**
Go to Integrations in the left sidebar. Click the integration you want (Slack, Zapier, GitHub, etc.) and follow the OAuth flow. Most integrations are active within 60 seconds.

**Is there a free trial?**
Yes. All new accounts start on a 14-day free trial of the Pro plan. No credit card is required to start. At the end of the trial, you are automatically moved to the free Starter tier unless you upgrade.

---

## Features

**How many projects can I create?**
Free plan: up to 3 projects. Pro plan: unlimited projects. Enterprise plan: unlimited projects with advanced permissions per project.

**Can I export my data?**
Yes. Go to Settings → Data → Export. You can export all your data as JSON or CSV. Enterprise accounts also get direct database export options.

**Does NovaDesk support API access?**
Yes. API access is available on Pro and Enterprise plans. Go to Settings → Developer → API Keys to generate your key. Full API documentation is at docs.novadesk.com/api.

**What are the file upload limits?**
Free: 10MB per file, 1GB total storage. Pro: 250MB per file, 100GB total storage. Enterprise: 1GB per file, unlimited storage.

**Is there a mobile app?**
Yes. NovaDesk is available on iOS (App Store) and Android (Google Play). The mobile app supports all core features except admin settings, which must be managed from the desktop.

---

## Security & Privacy

**Where is my data stored?**
All data is stored in AWS US-East-1 by default. Enterprise customers can request EU (Frankfurt) or Asia-Pacific (Singapore) regions.

**Is NovaDesk SOC 2 certified?**
Yes. NovaDesk is SOC 2 Type II certified. You can request our compliance report by emailing security@novadesk.com.

**Does NovaDesk support SSO?**
Yes. SAML 2.0 SSO is available on Enterprise plans. We support Okta, Azure AD, and Google Workspace. Setup typically takes 30 minutes with your IT team.

**How do I enable two-factor authentication?**
Go to Settings → Security → Two-Factor Authentication. We support authenticator apps (Google Authenticator, Authy) and SMS. We recommend authenticator apps for stronger security.

---

## Troubleshooting

**I can't log in to my account.**
First, try resetting your password via the "Forgot password" link on the login page. If you use SSO, contact your IT admin. If the issue persists, email support@novadesk.com with your account email.

**The app is loading slowly.**
Clear your browser cache and try a hard refresh (Ctrl+Shift+R). Check our status page at status.novadesk.com for any ongoing incidents. Try a different browser to rule out extension conflicts.

**I'm not receiving email notifications.**
Check your spam/junk folder first. Add notifications@novadesk.com to your safe senders list. Go to Settings → Notifications to confirm your preferences are enabled. If still not receiving emails, contact support.

**My integration stopped working.**
Go to Integrations, find the affected integration, and click Reconnect. Most issues are caused by expired OAuth tokens. If reconnecting doesn't fix it, try removing and re-adding the integration.

**I accidentally deleted a project. Can I recover it?**
Yes. Deleted projects are kept for 30 days. Go to Settings → Trash → Restore. After 30 days, deletion is permanent and cannot be recovered.
