# Troubleshooting

| Symptom | Check |
| --- | --- |
| Startup rejected | Check example.yaml field names, quoted "off", decimal thresholds, absolute canonical paths, directory overlap, metadata horizon and environment password. |
| Health 503 | Check both units, local /health on port 8181, camera mounts, nvidia-smi, model weights and recent terminal failures. The ASR health handler can be busy during requests. |
| CUDA startup fails | Check toolkit selection, device nodes, driver and sm_61 with cuobjdump. Free VRAM or reduce concurrent workloads. Try gpu_required false on fixtures to isolate the CPU path. |
| Audio appears absent | Use ffprobe -v error -show_streams on a private sample. Check optional camera audio mapping and source configuration. |
| Noisy or missed speech | Calibrate VAD threshold and minimum speech on labelled clips. Low confidence and unreliable ASR must remain review-only. |
| PermissionError, BlockingIOError or OSError | Check the lock, Linux file leases, CAP_LEASE, active writers, directory permissions, protected markers and mount boundaries. Never bypass the checks. |
| Detoxify fails offline | Check model cache permissions, shared TORCH_HOME and HF_HOME, then rerun models.sh with download access. |
| Backlog | Inspect unadmitted, queue age, latency, free GPU memory and file ages. Increase lookback before files age out. Do not assume a quiet camera is healthy. |
| Flag appears twice after a copy | The identifier survives same-filesystem renames. Content copies get distinct inodes. Do not use a copy-based organizer. |

Failed jobs retry twice after 60 seconds. After correcting the cause, stop the service, switch to dry-run, and execute the following before starting again.

```sh
cd /opt/camera-moderator
sudo -u cammod .venv/bin/python -m camaudiomod.app /etc/camera-moderator/config.yaml --retry-failed
```
