<!-- Logo -->
<h1 align="center">Camera Audio Mod</h1>

<!-- Tagline -->
<h4 align="center">Local speech moderation for security camera recordings.</h4>

<!-- Badges -->
<div align="center">
  <a href="https://github.com/willtheorangeguy/camera-audio-mod/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/willtheorangeguy/camera-audio-mod/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="GitHub Issues" src="https://img.shields.io/github/issues/willtheorangeguy/camera-audio-mod">
  <img alt="GitHub Pull Requests" src="https://img.shields.io/github/issues-pr/willtheorangeguy/camera-audio-mod">
  <img alt="License" src="https://img.shields.io/github/license/willtheorangeguy/camera-audio-mod">
</div>

<!-- Nav -->
<p align="center">
  <a href="#key-features">Key Features</a> •
  <a href="#installation">Installation</a> •
  <a href="#usage">Usage</a> •
  <a href="#documentation">Documentation</a> •
  <a href="#support">Support</a> •
  <a href="#contributing">Contributing</a> •
  <a href="#license">License</a>
</p>

Camera Audio Mod reviews audio in completed MKV clips from [camera-scripts](https://github.com/willtheorangeguy/camera-scripts). It runs locally and starts in **dry-run mode**. For motion review, see [CamReview](https://github.com/willtheorangeguy/camera-review).

## Key Features

- Skip silent clips with Silero VAD and transcribe speech with CUDA-accelerated whisper.cpp.
- Combine phrase lists, Detoxify and optional local Ollama classification.
- Review flagged recordings, manage quarantine and restore clips through the dashboard.
- Resume interrupted jobs with SQLite and monitor the queue with Prometheus and Grafana.
- Preserve uncertain results and indications of harm for review.

## Installation

See the [Linux installation guide](docs/installation.md) for GPU, storage and access requirements. On a prepared Ubuntu host with CUDA Toolkit 12.9 installed, run

```bash
git clone https://github.com/willtheorangeguy/camera-audio-mod.git
cd camera-audio-mod
sudo bash deploy/install.sh
```

The installer leaves both services stopped. Start with [disposable fixtures](docs/getting-started.md) and read-only recording access.

## Usage

After configuring the fixture directory and starting the services, check the health endpoint.

```bash
curl -f http://127.0.0.1:8765/health
```

Visit <http://127.0.0.1:8765/> to review proposed actions. Independent recorder retention still applies.

## Documentation

[Documentation site](https://williamvdg.me/camera-audio-mod/) · [Quickstart](docs/quickstart.md) · [Getting started](docs/getting-started.md) · [Configuration](docs/configuration.md) · [Dashboard](docs/usage.md) · [API](docs/api.md) · [Deployment](docs/deployment.md) · [Troubleshooting](docs/troubleshooting.md) · [Development](docs/development.md)

## Support

File an [issue](https://github.com/willtheorangeguy/camera-audio-mod/issues/new/choose).

## Contributing

Contributions welcome. See the org-wide [Contributing Guide](https://github.com/willtheorangeguy/.github/blob/main/CONTRIBUTING.md) and [Code of Conduct](https://github.com/willtheorangeguy/.github/blob/main/CODE_OF_CONDUCT.md).

## License

MIT — see [`LICENSE.md`](LICENSE.md).
