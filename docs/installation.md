# Installation

## Host requirements

Use an x86-64 Ubuntu 24.04 host or VM with local Linux storage supporting read leases, atomic renameat2 and directory fsync. Start with 6–8 CPU threads, 12–16 GiB RAM, 25 GiB free for installation and models, and separate space for quarantine. These are sizing suggestions. Use fast local disk for SQLite. A manually created unprivileged LXC needs matching NVIDIA userspace libraries and host driver, permitted NVIDIA device nodes including UVM, mapped IDs and recording ACLs, systemd, and working CAP_LEASE or ownership of recorder files. Test leases inside the container. A VM with PCI passthrough is another option. Avoid simultaneous passthrough of the same card to multiple VMs. No LXC is provisioned here.

Keep the application and recorder on the same kernel and filesystem for write modes. Remote SMB and NFS mounts cannot guarantee local lease semantics. Keep existing SMB clients read-only. Mount the common parent so recordings and private quarantine are siblings on one filesystem. Never put quarantine under the recursive cleanup root or on an SMB share.

The [GTX 1080 Ti is Pascal](https://developer.nvidia.com/cuda-legacy-gpus). Use CUDA Toolkit 12.9 Update 1 and a Pascal-capable Linux driver compatible with [12.9.1](https://docs.nvidia.com/cuda/archive/12.9.1/cuda-toolkit-release-notes/index.html), e.g. 575.57.08 or a supported later Pascal branch. Follow the [NVIDIA Linux installation guide](https://docs.nvidia.com/cuda/archive/12.9.1/cuda-installation-guide-linux/index.html) for the matching repository and driver. For LXC, install the kernel driver on the host only. With NVIDIA's Ubuntu repository configured:

```sh
sudo apt-get install cuda-toolkit-12-9
nvidia-smi --query-gpu=index,name,driver_version,compute_cap,memory.free --format=csv
/usr/local/cuda-12.9/bin/nvcc --version
findmnt -T /media/recordings
systemctl cat camera-recorder@living camera-recording-organizer camera-recording-cleanup
```

Inspect recorder output locally and redact any camera URLs before sharing. Select the GPU index in YAML. The build pins [whisper.cpp v1.8.2](https://github.com/ggml-org/whisper.cpp/tree/v1.8.2), sets CMAKE_CUDA_ARCHITECTURES=61 and checks the binary for sm_61. The server disables flash attention for GPU runs and checks the backend log for CUDA. reserve_mb is a sampled minimum free-space gate before transcription, not a hard VRAM partition. Plex and Ollama can still allocate memory during inference. Use one persistent server and limit concurrent GPU requests. Schedule heavy workloads separately.

## Native installation

Run from the repository root on the Linux target, with services stopped on upgrades. Review the installer before using sudo. Downloads require internet access during setup only. The installer leaves services stopped, config intact on upgrades and passwords outside YAML.

```sh
sudo bash deploy/install.sh
sudoedit /etc/camera-moderator/config.yaml
sudoedit /etc/camera-moderator.env
sudo cat /etc/camera-moderator.env  # private terminal only
sudo systemd-analyze verify /etc/systemd/system/camera-{whisper,moderator}.service
```

The installer generates a random Basic password. The initial user is admin. Keep the environment file root-only. Optionally add HEALTHCHECK_URL with your ping URL. Heartbeats carry no transcript or recording data. Use a self-hosted endpoint if desired. No inference goes through Healthchecks.

Grant read traversal on the parent and read access to existing and new camera files. Save the ACLs first. Adjust the paths if the example differs. Use a read-only bind mount for stronger isolation.

```sh
sudo getfacl -Rp /media/recordings | sudo tee /root/camera-acls.before >/dev/null
sudo setfacl -m u:cammod:rx /media/recordings
for cam in living upstairs basement garage; do
  dir="/media/recordings/$cam"
  sudo setfacl -R -m u:cammod:rX "$dir"
  sudo find "$dir" -type d -exec setfacl -m d:u:cammod:rx {} +
done
```

## Verify the installation

```bash
sudo -u cammod nvidia-smi
sudo systemctl enable --now camera-whisper.service
curl -f http://127.0.0.1:8181/health
sudo systemctl enable --now camera-moderator.service
curl -f http://127.0.0.1:8765/health
curl -u admin http://127.0.0.1:8765/metrics
sudo journalctl -fu camera-moderator
```

Allow time for initial model load. Check the health result again after startup. Visit <http://127.0.0.1:8765/> through an SSH tunnel or deploy behind TLS. The systemd unit enforces read-only recordings by default. Test first with four disposable directories configured as camera roots. Camera YAML overrides merge recursively into the default policy. The dashboard rewrites YAML atomically and removes comments. Reopen the page after an external edit. Restart both services after manual YAML or model changes. The dashboard shows the last 200 flagged rows and 60 recent jobs plus errors, pending work and quarantine.

## Docker

The [Compose deployment](deployment.md#optional-docker) runs the web application and workers in a container. It still needs the native Whisper service, model cache, lock file and service account.

## Upgrading

Back up the SQLite state, configuration and quarantine together. Stop both services, update the checkout and rerun `sudo bash deploy/install.sh`. The installer retains existing configuration files. Compare them with the [current example](configuration.md#complete-example) and repeat the verification steps before allowing writes.

## Uninstalling

Restore any wanted recordings before removing units or accounts. Follow [Backup and recovery](deployment.md#backup-and-recovery) to preserve the recorder and existing storage.
