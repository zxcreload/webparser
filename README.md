# WebDocsParser v3.1

Recursive documentation parser with AI-driven noise reduction and encoding fixes.

## Installation
```bash
pip install requests beautifulsoup4
```

## Usage
### CLI
```bash
python webdocsparser.py <url> [output_name]
```

### Import
```python
from webdocsparser import Parser
p = Parser("https://example.com/docs")
p.run("my_docs")
```

## Status Codes
- 100: Initialization
- 200: URL fetched successfully
- 201: AI processing success
- 400: Task completed
- 401: URL fetch failed
- 500: AI processing failed (auto-retry)
