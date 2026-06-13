import { SESv2Client, SendEmailCommand } from '@aws-sdk/client-sesv2'

// Default credential provider chain (no explicit credentials): reads
// AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY from env on Vercel today, and an
// IAM role automatically if/when this app moves to AWS. Portable either way.
const ses = new SESv2Client({ region: process.env.AWS_REGION || 'us-east-1' })

const FROM_EMAIL = process.env.WAITLIST_FROM_EMAIL || 'support@pitchscout.ai'
const NOTIFY_EMAIL = process.env.WAITLIST_NOTIFY_EMAIL || 'dpalmer.it@gmail.com'

// Brand tokens (mirror the site design system)
const INK = '#11151C'
const SURFACE = '#141920'
const BORDER = '#1e2535'
const PAPER = '#F6F4EF'
const MUTED = '#9aa5b1'
const GREEN = '#36D17D'

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function row(label: string, value: string): string {
  return `
    <tr>
      <td style="padding:10px 16px;border-bottom:1px solid ${BORDER};color:${MUTED};font-size:12px;text-transform:uppercase;letter-spacing:0.08em;white-space:nowrap;vertical-align:top;">${label}</td>
      <td style="padding:10px 16px;border-bottom:1px solid ${BORDER};color:${PAPER};font-size:14px;">${value}</td>
    </tr>`
}

function shell(heading: string, rowsHtml: string): string {
  return `<!doctype html><html><body style="margin:0;background:${INK};padding:24px;font-family:Helvetica,Arial,sans-serif;">
    <table role="presentation" width="100%" style="max-width:560px;margin:0 auto;background:${SURFACE};border:1px solid ${BORDER};border-radius:12px;overflow:hidden;">
      <tr><td style="padding:20px 24px;border-bottom:1px solid ${BORDER};">
        <div style="color:${GREEN};font-size:11px;font-weight:700;letter-spacing:0.18em;text-transform:uppercase;">PitchScout AI</div>
        <div style="color:${PAPER};font-size:18px;font-weight:700;margin-top:4px;">${heading}</div>
      </td></tr>
      <tr><td style="padding:8px 8px 16px;"><table role="presentation" width="100%">${rowsHtml}</table></td></tr>
    </table>
  </body></html>`
}

async function sendEmail(opts: {
  to: string
  replyTo?: string
  subject: string
  html: string
}): Promise<void> {
  await ses.send(
    new SendEmailCommand({
      FromEmailAddress: `PitchScout AI <${FROM_EMAIL}>`,
      Destination: { ToAddresses: [opts.to] },
      ReplyToAddresses: opts.replyTo ? [opts.replyTo] : undefined,
      Content: {
        Simple: {
          Subject: { Data: opts.subject, Charset: 'UTF-8' },
          Body: { Html: { Data: opts.html, Charset: 'UTF-8' } },
        },
      },
    }),
  )
}

export async function sendWaitlistNotification(input: {
  name: string
  email: string
}): Promise<void> {
  const ts = new Date().toISOString()
  const rows =
    row('Name', escapeHtml(input.name)) +
    row('Email', escapeHtml(input.email)) +
    row('Source', 'Landing page waitlist') +
    row('Received', ts)
  await sendEmail({
    to: NOTIFY_EMAIL,
    replyTo: input.email,
    subject: `New waitlist signup — ${input.name}`,
    html: shell('New waitlist signup', rows),
  })
}

export async function sendContactMessage(input: {
  name: string
  email: string
  message: string
}): Promise<void> {
  const ts = new Date().toISOString()
  const rows =
    row('Name', escapeHtml(input.name)) +
    row('Email', escapeHtml(input.email)) +
    row('Message', escapeHtml(input.message).replace(/\n/g, '<br>')) +
    row('Source', 'Contact page') +
    row('Received', ts)
  await sendEmail({
    to: NOTIFY_EMAIL,
    replyTo: input.email,
    subject: `Contact form — ${input.name}`,
    html: shell('New contact message', rows),
  })
}
