# agentmail

Give an agent its own hosted email inbox: send mail, receive replies, complete
email OTP flows, and drive inbound email loops through the `agentmail` CLI.

## When to use

- The agent needs an email address it owns, not an IMAP login to a human's mailbox.
- A task involves email OTP / verification-code flows, replies, threads, labels, or attachments.
- Inbound mail should arrive as events (webhook or WebSocket) rather than by polling.

Do not use this for operating an existing personal mailbox over IMAP/SMTP; use
the `himalaya` skill for that.

| Field | Value |
|---|---|
| Origin | Vendored from the Hermes Agent optional skill library |
| Upstream | `%LOCALAPPDATA%/hermes/hermes-agent/optional-skills/email/agentmail` (Hermes `6f6200d`) |
| Author / License | Haakam Aujla (Haakam21), AgentMail / MIT |
| Baseline | skill v1.0.0, 2026-12-14 |
| Local modifications | None (files copied verbatim) |
| Runtime tier | D2 — external install: `npm install -g agentmail-cli@latest` |

## Trigger conditions

- 用户想给 agent 一个自己的邮箱（`*@agentmail.to`）。
- 需要发信 / 收信 / 线程回复 / 转发 / 标签 / 附件。
- 需要邮件 OTP、验证码流程，或 webhook / WebSocket 收信。

## Setup

```bash
npm install -g agentmail-cli@latest
export AGENTMAIL_API_KEY="am_..."
agentmail inboxes list --format json
```

No key yet: follow `references/signup.md` (needs a human email to receive the OTP).

## Sync notes

Upstream lives in the local Hermes install and is not a tagged release; re-diff
`optional-skills/email/agentmail` before assuming this copy is current.
