# Facebook comment approval publisher

This repository contains the execution side of the Facebook comments workflow.

## Safety model

- Make sends **only** the Notion page ID in a GitHub `repository_dispatch` event.
- The workflow fetches the Notion page directly and checks that `Status` is exactly `Approved`.
- It reads the original Facebook comment ID and the approved reply from Notion.
- It replies to the original comment through Meta Graph API.
- It changes Notion status to `Published` only after Meta confirms success.
- It never prints comment text, reply text, page access tokens, or Notion credentials to logs.
- Installing these files alone does not send a reply. The workflow runs only after a dispatch event.

## Required GitHub Actions secrets

Set these in **Settings → Secrets and variables → Actions → New repository secret**:

- `NOTION_TOKEN`: a Notion integration token with access to the Facebook Comments data source.
- `META_PAGE_ACCESS_TOKEN`: a Page Access Token with the required page engagement permissions.

## Repository variables

Set these in **Settings → Secrets and variables → Actions → Variables**:

- `NOTION_DATA_SOURCE_ID`: `42a4270d-a833-8157-a01d-000b8a405ed2`
- `META_GRAPH_API_VERSION`: a currently supported Graph API version.

## Make dispatch payload

The second Make scenario should dispatch event type `publish-approved-facebook-reply` with this minimal payload:

```json
{ "notion_page_id": "<Notion page ID>" }
```

Do not include customer names, comment text, reply text, or access tokens in the dispatch payload.

## Important

The repository is public. Keep customer content and credentials out of commits, workflow inputs, and logs. Do not enable the Make dispatch scenario until GitHub secrets, Notion integration access, and the Meta Page Access Token are configured and safely verified.
