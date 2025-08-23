# HiringAgent Development Conventions

## Overview

This document outlines the development conventions used in the HiringAgent project to ensure consistency and maintainability across the codebase.

## Testing and Example Usage Convention

**CRITICAL REQUIREMENT**: Every crawler file MUST include comprehensive example usage in the `if __name__ == "__main__":` block.

### Why This Convention Exists

1. **Immediate Testing**: Developers can run `python crawler_file.py` to test functionality
2. **Living Documentation**: Examples serve as documentation of how to use the crawler
3. **Debugging Aid**: Helps identify issues during development and maintenance
4. **Learning Tool**: New developers can understand usage patterns quickly
5. **Validation**: Ensures all functions work as expected with real data

### Example Usage Requirements

Every crawler must implement comprehensive testing that includes:

1. **Multiple Test Scenarios**: Various inputs including edge cases
2. **Detailed Output**: Formatted results with meaningful data interpretation
3. **Error Handling**: Graceful error handling and meaningful error messages
4. **Statistical Analysis**: Aggregate analysis of results when testing multiple items
5. **Usage Tips**: Practical guidance for using the crawler effectively
6. **Code Examples**: Copy-paste ready examples for common use cases

### Template Structure

```python
if __name__ == "__main__":
    # Required imports for testing
    import time
    import json
    
    # Initialize the crawler
    crawler = SomeCrawler()
    
    print("=" * 80)
    print("SomeCrawler - Comprehensive Testing")
    print("=" * 80)
    
    # Define test cases
    test_cases = [
        ("test_input_1", "Description of test case"),
        ("test_input_2", "Another test scenario"),
        ("edge_case_input", "Edge case description")
    ]
    
    print(f"Testing {len(test_cases)} scenarios...")
    print("-" * 80)
    
    results = []
    
    for i, (test_input, description) in enumerate(test_cases, 1):
        print(f"\n{i}. Testing {description}")
        print("=" * 50)
        
        try:
            # Add delays to respect rate limits
            if i > 1:
                time.sleep(2)  # Adjust based on API limits
            
            # Execute test
            result = crawler.main_function(test_input)
            
            if result:
                results.append((test_input, result))
                
                # Display formatted results with detailed analysis
                print(f"✅ Success: {description}")
                print(f"   Key Metric 1: {result.get('metric1', 'N/A')}")
                print(f"   Key Metric 2: {result.get('metric2', 'N/A')}")
                # ... more detailed formatting
                
            else:
                print(f"⚠️  No data found for {test_input}")
                
        except Exception as e:
            print(f"❌ Error testing {test_input}: {e}")
    
    # Comprehensive summary analysis
    print(f"\n{'=' * 80}")
    print("COMPREHENSIVE ANALYSIS SUMMARY")
    print("=" * 80)
    
    if results:
        print(f"✅ Successfully analyzed: {len(results)} out of {len(test_cases)} test cases")
        
        # Aggregate statistics
        # Calculate meaningful metrics across all results
        
        # Top performers analysis
        # Show best examples from the test data
        
    else:
        print("❌ No successful analyses completed")
    
    # API usage information
    print(f"\n📊 API USAGE SUMMARY:")
    if hasattr(crawler, 'rate_limit_remaining'):
        print(f"   Remaining API requests: {crawler.rate_limit_remaining}")
    
    print(f"\n{'=' * 80}")
    print("✅ Testing Complete!")
    
    # Essential usage tips
    print("💡 Usage Tips:")
    print("   - Tip 1: Key insight about effective usage")
    print("   - Tip 2: Performance or best practice tip")
    print("   - Tip 3: Error handling or troubleshooting tip")
    
    # Practical examples
    print(f"\n🎯 EXAMPLE USE CASES:")
    print("-" * 40)
    print("# Basic usage example:")
    print("crawler = SomeCrawler()")
    print("result = crawler.main_function('input')")
    print("if result['key_metric'] > threshold:")
    print("    print('Meets criteria!')")
    print()
    print("# Advanced usage example:")
    print("# More complex scenario with multiple steps")
    
    print("=" * 80)
```

### Real-World Examples

See the implemented examples in:
- `hiringagent/crawlers/github_crawler.py` - Tests trending repos, user analysis, undervalued repositories
- `hiringagent/crawlers/twitter_crawler.py` - Tests engagement analysis across multiple developers
- `hiringagent/crawlers/linkedin_crawler.py` - Tests comprehensive profile analysis

### Benefits of This Convention

1. **Quality Assurance**: Ensures all crawler functions work properly
2. **Documentation**: Provides clear usage examples for other developers
3. **Debugging**: Makes it easy to test specific functionality
4. **Learning**: New team members can see how to use each crawler
5. **Integration**: Validates that crawlers work well with the overall system

## Import Conventions

## Import Order and Style

### 1. Standard Library Imports
Always import standard library modules first:
```python
import os
import sys
from datetime import datetime
```

### 2. Third-Party Imports
Import third-party packages second:
```python
import requests
import sqlalchemy
from flask import Flask
```

### 3. Local Package Imports
Import local modules with the full package prefix:
```python
from hiringagent.database.models import Developer
from hiringagent.crawlers.github_crawler import GitHubCrawler
from hiringagent.analysis.metrics_calculator import MetricsCalculator
from hiringagent.config import DATABASE_URI
```

## Import Prefix Convention

### Required Prefix
All local imports within the HiringAgent package must be prefixed with `hiringagent.` to:
- Explicitly indicate the package origin
- Avoid naming conflicts
- Make dependencies clear
- Support proper package structure

### Examples of Correct Usage

#### ✅ Correct (with prefix)
```python
# In hiringagent/main.py
from hiringagent.database.models import init_db, Developer
from hiringagent.crawlers.github_crawler import GitHubCrawler
from hiringagent.crawlers.twitter_crawler import TwitterCrawler
from hiringagent.analysis.metrics_calculator import MetricsCalculator
from hiringagent.config import DATABASE_URI, COST_OF_LIVING_ADJUSTMENTS

# In hiringagent/dashboard/app.py
from hiringagent.database.models import Developer
from hiringagent.config import DATABASE_URI

# In hiringagent/crawlers/tasks.py
from hiringagent.crawlers.github_crawler import GitHubCrawler
from hiringagent.crawlers.linkedin_crawler import LinkedInCrawler
from hiringagent.database.models import Developer, init_db
from hiringagent.analysis.metrics_calculator import MetricsCalculator

# In hiringagent/crawlers/linkedin_scrapy/spiders/linkedin_spider.py
from hiringagent.crawlers.linkedin_scrapy.items import LinkedInProfileItem
```

#### ❌ Incorrect (without prefix)
```python
# These will cause import errors or ambiguity
from database.models import Developer  # Missing hiringagent. prefix
from crawlers.github_crawler import GitHubCrawler  # Missing hiringagent. prefix
from config import DATABASE_URI  # Missing hiringagent. prefix
```

## Special Cases

### Relative Imports
Relative imports are allowed within the same package when appropriate:
```python
# In hiringagent/analysis/excitement_metrics.py
from .metrics_calculator import MetricsCalculator

# In hiringagent/crawlers/tasks.py
from .github_crawler import GitHubCrawler
```

### Package-Level Imports
For imports at the package level (e.g., `__init__.py`), use absolute imports:
```python
# In hiringagent/__init__.py
from .config import *
from .database.models import *
```

## Import Aliases

Use aliases for long or commonly used imports:
```python
import pandas as pd
import numpy as np
from hiringagent.analysis.metrics_calculator import MetricsCalculator as MC
```

## Best Practices

### 1. Be Explicit
Always use the full package path rather than relying on `sys.path` modifications.

### 2. Avoid Wildcard Imports
Avoid `from module import *` except in `__init__.py` files for package-level exports.

### 3. Group Imports Logically
Group imports in the order: standard library, third-party, local package.

### 4. Keep Imports Organized
Use blank lines to separate import groups and maintain readability.

### 5. Use Type Hints
Include type hints for better code documentation and IDE support:
```python
from typing import Dict, List, Optional
from hiringagent.database.models import Developer
```

## Testing Imports

After making import changes, verify they work by:

1. **Running the main application**:
   ```bash
   python -m hiringagent.main
   ```

2. **Testing individual modules**:
   ```bash
   python -c "from hiringagent.crawlers.github_crawler import GitHubCrawler; print('Import successful')"
   ```

3. **Using Python's import checker**:
   ```bash
   python -c "import hiringagent; print('Package imports OK')"
   ```

## Troubleshooting

### Common Import Issues

1. **ModuleNotFoundError**: Check if the `hiringagent.` prefix is missing
2. **ImportError**: Verify the module path and package structure
3. **Circular Imports**: Refactor to avoid circular dependencies between modules

### Verification Steps

1. Ensure all Python files are in the correct directory structure
2. Check that `__init__.py` files exist in all package directories
3. Verify the `PYTHONPATH` includes the project root
4. Test imports from different execution contexts (project root, subdirectories)

## Migration Guide

### For Existing Code

1. **Identify local imports** without the `hiringagent.` prefix
2. **Add the prefix** to all local package imports
3. **Test the changes** to ensure functionality is preserved
4. **Update documentation** if necessary

### Example Migration

**Before:**
```python
# In main.py
from database.models import Developer
from crawlers.github_crawler import GitHubCrawler
from config import DATABASE_URI
```

**After:**
```python
# In main.py
from hiringagent.database.models import Developer
from hiringagent.crawlers.github_crawler import GitHubCrawler
from hiringagent.config import DATABASE_URI
```

## Tools and Automation

Consider using tools like `isort` and `black` to automatically format imports according to these conventions:

```bash
isort your_file.py  # Sorts imports according to conventions
black your_file.py  # Formats code including import style
```

## References

- [Python Import System Documentation](https://docs.python.org/3/reference/import.html)
- [PEP 8 Style Guide](https://peps.python.org/pep-0008/#imports)
- [Google Python Style Guide - Imports](https://google.github.io/styleguide/pyguide.html#223-imports)