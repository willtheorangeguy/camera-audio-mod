# Configuration

## Precedence

The native service reads `/etc/camera-moderator/config.yaml`. The dashboard saves changes to the same file. Each camera inherits the default policy. Its `overrides` recursively merge nested mappings and replace lists. In the example, garage changes the insult threshold while inheriting every other threshold. Camera overrides cannot change the global mode.

Stop the moderator before editing YAML externally. Restart both units after changing model or server settings. To validate a file without starting services, run this from the installed directory.

```bash
cd /opt/camera-moderator
sudo -u cammod .venv/bin/python -c 'from camaudiomod.config import read; print(read("/etc/camera-moderator/config.yaml").mode)'
```

## File settings

| Keys | Meaning |
| --- | --- |
| `state`, `quarantine`, `cameras.*.root` | Use distinct canonical absolute directories. Keep quarantine private and outside recorder cleanup. |
| `lock`, `protected` | Use the shared maintenance lock and full-path glob exemptions. A sibling `clip.hold` protects `clip.mkv`. |
| `settle_seconds`, `scan_seconds`, `lookback_hours` | Minimum file age, polling interval and maximum age for discovery. |
| `metadata_days`, `max_seconds` | Metadata retention must outlast the lookback. Clip length has a 600-second configuration ceiling. |
| `workers`, `queue_limit` | Worker threads and admitted jobs. The engine serializes work per camera. |
| `mode`, `allow_delete`, `daily_limit`, `expiry_days` | Global action limit, deletion permission, rolling removal cap and quarantine lifetime. Zero days disables expiry. |
| `asr.backend`, `model`, `port`, `language` | Whisper backend, installed weights, local listener and language. |
| `asr.gpu`, `gpu_required`, `reserve_mb`, `threads` | GPU index, CUDA requirement, sampled free memory gate and CPU thread count. |
| `asr.vad_threshold`, `speech_ms`, `min_logprob`, `second_pass` | Speech sensitivity, minimum duration, ASR confidence cutoff and retry control. |
| `policy.version`, `keywords`, `words`, `allow`, `fuzzy`, `harm` | Version label, rule activation, phrase groups, exceptions, approximate matching and protective cues. |
| `policy.detox`, `thresholds`, `actions` | Toxicity model switch, seven score thresholds and category decisions. |
| `policy.context`, `endpoint`, `llm`, `min_context` | Context invocation, loopback Ollama URL, model tag and confidence floor. Quote `"off"` to preserve its string type. |
| `web.bind`, `port`, `auth`, `users`, `trusted_proxy` | Listener IP and port, Basic or proxy authentication, approved identities and direct proxy address. |
| `web.metrics`, `metrics_auth` | Enable the Prometheus route and require authentication. |
| `log_level`, `heartbeat_seconds` | Logging verbosity and minimum interval between successful heartbeat attempts. |

## Environment variables

Keep credentials in the root-only `/etc/camera-moderator.env` file.

| Variable | Example or source |
| --- | --- |
| `CAMMOD_PASSWORD` | Installer-generated secret. Basic authentication requires at least 16 characters. |
| `HEALTHCHECK_URL` | Optional private ping URL from the monitoring service. Omit to disable. |
| `TORCH_HOME`, `HF_HOME` | The native unit points these to `models/torch` and `models/hf` under the installation prefix. |
| `HF_HUB_OFFLINE` | The service sets `1` to use the local cache. |

## Complete example

The site includes the [repository example](https://github.com/willtheorangeguy/camera-audio-mod/blob/main/example.yaml) used by the installer.

```yaml
--8<-- "example.yaml"
```

## Models and privacy

- [Silero VAD](https://github.com/snakers4/silero-vad) runs on CPU, initially at 0.28 probability and 160 ms minimum speech with padding. Tune against labelled quiet speech, fan noise and television. Silence skips Whisper. Speech triggers full-clip transcription to retain timing and surrounding context.
- FFprobe checks duration and streams. FFmpeg decodes only mono audio to in-memory 16 kHz PCM with error checking. Invalid lengths, missing confidence, timeouts and unexpected responses preserve the source. A missing audio track is recorded as a skip. Media corruption confined to video can go undetected because video is not decoded.
- [Whisper weights](https://huggingface.co/ggerganov/whisper.cpp) default to small.en. Use language en for English, or auto with a multilingual model after validation. Detoxify unbiased is English-oriented. Benchmark before changing language.
- [Detoxify unbiased](https://github.com/unitaryai/detoxify) uses CPU PyTorch and the public c7548aa0 checkpoint. The installation script warms the tokenizer and config cache. Hugging Face is offline during service operation. Overlong inputs and invalid scores fail closed. Tune all seven thresholds separately.
- Optional [Qwen3-4B Q4_K_M](https://ollama.com/library/qwen3:4b-q4_K_M) uses a local Ollama server. Run `ollama pull qwen3:4b-q4_K_M` and `ollama show qwen3:4b-q4_K_M`. Disable Ollama cloud features on the daemon, restrict its outbound traffic and use only installed local weights. Keep inference on loopback. Set context to candidates for a second opinion or always for independent screening. [Structured output](https://docs.ollama.com/capabilities/structured-outputs) requires exact segment times and matching excerpts. A recommendation never commands a filesystem operation. Spoken content is untrusted. Even a grounded quote cannot prove the label is correct.
- Keep the inference host single-tenant. Whisper and Ollama have local APIs with no app authentication. Do not expose their ports through Traefik. Do not enable request body logging. PCM, transcript text and evidence exist in memory during inference. SQLite retains segment timing and confidence, rule fragments by index, scores, operational metadata and paths. Disable core dumps and protect swap and backups.

## Action rules

1. Whole-word phrases use case folding and tolerate punctuation. Allowlisted phrases suppress keyword matches only. Fuzzy matches trigger review. Harm cues and threat detections always preserve for review. Extend the harm vocabulary for your household. Disagreement, weak evidence, possible phrase fragments, unsupported context, noisy ASR and multiple conflicting actions block destructive decisions.
2. Adjacent files of one camera within three seconds can join exact rule phrases. Only rule indices persist. Both files are flagged, including after a restart with the same configuration. Fuzzy matching, Detoxify and context use individual clips. Split words, large gaps and inaccurate ASR timestamps can defeat matching.
3. Category actions are keep, flag, quarantine or delete. Unspecified actions flag. Direct deletion needs an exact keyword and unanimous category action. The optional second transcription uses a different temperature for deletion and timed quarantine candidates. Disagreement sends the case to review. A low-confidence first pass remains protected even if the retry looks better.
4. Dry-run reports would-delete or would-quarantine. Quarantine mode caps delete at quarantine. Delete mode honors category-specific actions. The sample has no delete rules. Positive expiry_days schedules permanent removal of eligible quarantined clips even in quarantine mode. Both expiry and delete mode require allow_delete. Zero expiry disables timed removal. Configuration changes protect prior quarantines from automatic expiry. A rolling 24-hour limit includes interrupted deletion attempts. Flagged and protected files remain subject to independent recorder retention.
5. The private staging directory and durable operation states allow recovery after interruption. The service checks file identity, link count, lease and SHA-256 before moving. It never overwrites a restore destination. It cannot prevent a privileged or uncooperative external writer from changing the namespace. Keep directories trusted. Holds block this app's future actions and clear expiry. For evidence that must survive ordinary retention, preserve a separate protected copy outside the recorder tree.

See [operations](deployment.md) for opt-in write permissions, OIDC, monitoring, Docker, recovery and removal. See [validation](testing.md) for tests, calibration and benchmarks.
