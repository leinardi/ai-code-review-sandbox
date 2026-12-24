# ai-code-review-sandbox

Test pull requests for [ai-code-review](https://github.com/leinardi/ai-code-review). Nothing here is
meant to be used.

| Workflow | What it shows |
| --- | --- |
| [`context-probe`](.github/workflows/context-probe.yaml) | Which secrets and token permissions a run gets, for same-repository, fork and Dependabot pull requests, and whether an automatic review would start |
| [`app-probe`](.github/workflows/app-probe.yaml) | What the reviewer's GitHub App may do: post, hide, approve and dismiss reviews, resolve threads |
| [`old-pin`](.github/workflows/old-pin.yaml) | Nothing: its outdated pin makes Dependabot open a pull request |

The results are recorded in ai-code-review's `docs/internal/brainstorm.md`.

## License

[MIT](LICENSE)

The folder rust/ has a small project.
