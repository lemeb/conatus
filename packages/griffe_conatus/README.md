# Griffe Conatus extension

This extension for [`Griffe`](https://mkdocstrings.github.io/griffe/) adds
support for Conatus actions in [`MkDocstrings`](https://mkdocstrings.github.io/)
documentation.

## Installation

### MkDocs

```yaml title="mkdocs.yml"
plugins:
- mkdocstrings:
    handlers:
      python:
        import:
        - https://docs.conatus-ai.com/latest/objects.inv
        options:
          extensions:
          - griffe_conatus
```

See [MkDocs usage in Griffe's documentation](https://mkdocstrings.github.io/griffe/extensions/#in-mkdocs).
