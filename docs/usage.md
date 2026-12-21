# Dashboard

Open the dashboard through a local connection or SSH tunnel. Sign in with an allowed username and the password from the environment file. Verify the mode at the top of the page before making changes.

## Review a recording

1. Check the camera card for pending and failed jobs. The queue shows the earliest admitted recordings first.
2. Find the recording in the processing log or flagged history. Match the camera, timestamp and path. The displayed time uses the browser's timezone.
3. Compare the categories and scores with the reason. A safety check can request review without finding an offensive phrase.
4. Review the source MKV privately. The dashboard shows metadata and does not stream household audio.

| Action | What happened |
| --- | --- |
| `keep` | The clip remains at its source, including silence and no-audio skips. |
| `flag` | The clip needs review. Check whether independent retention could remove it. |
| `would-delete` or `would-quarantine` | Dry-run reported a proposed action. The source remains in place. |
| `quarantined` | The service moved the clip into private storage. Check expiry. |
| `restored` | The clip returned to its original path with an application hold. |
| `deleted` | The application removed the recording. Recovery requires an independent backup. |

## Hold or restore

Select **hold** to stop automatic action on a job and clear its expiry. There is no release control. Select **restore** only when the original parent exists and the destination is free. The original modification time can make a restored clip immediately eligible for recorder cleanup.

## Edit policy

Use **Policy** to edit the default actions, phrase lists, exceptions and numeric thresholds. The JSON fields require valid JSON, including double-quoted strings. Check camera overrides in [Configuration](configuration.md) before saving. If the revision changed, reload the page and apply your edits to the current settings.
