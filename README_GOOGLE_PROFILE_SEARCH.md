# Google Profile Search System

A comprehensive system for discovering and extracting profile information from Google search results. This system can find GitHub, LinkedIn, Twitter, StackOverflow, personal websites, and other professional profiles for individuals.

## Features

### Core Capabilities
- **Multi-Platform Search**: Discovers profiles across GitHub, LinkedIn, Twitter, StackOverflow, Medium, Dev.to, Behance, Dribbble, and personal websites
- **Intelligent Query Generation**: Creates multiple search variations using name variations, company context, skills, and location
- **Profile Information Extraction**: Extracts detailed information from discovered profiles
- **Confidence Scoring**: Assigns confidence scores to each discovered profile
- **Data Aggregation**: Combines information from multiple sources into comprehensive profiles
- **Database Storage**: Persists all search results and extracted data
- **Rate Limiting**: Implements ethical crawling practices with configurable delays

### Profile Types Discovered
1. **GitHub Profiles**: Repositories, stats, bio, activity patterns
2. **LinkedIn Profiles**: Job titles, company information, visible content
3. **Twitter/X Profiles**: Handle identification and basic info
4. **StackOverflow Profiles**: Reputation, badges, top technologies
5. **Personal Websites**: Bio, contact information, projects
6. **Developer Platforms**: Medium, Dev.to profiles
7. **Design Portfolios**: Behance, Dribbble profiles

## Installation

```bash
# Install required dependencies
pip install requests beautifulsoup4 sqlalchemy psycopg2-binary

# Ensure your database is configured in config.py
```

## Quick Start

### Using the Command Line Interface

```bash
# Basic search
python hiringagent/cli/profile_search_cli.py search "John Doe"

# Advanced search with company and skills
python hiringagent/cli/profile_search_cli.py search "Sarah Chen" --company "Google" --skills "Python,Machine Learning"

# Search with location context
python hiringagent/cli/profile_search_cli.py search "Alex Rodriguez" --location "San Francisco" --skills "React,Node.js"

# View search history
python hiringagent/cli/profile_search_cli.py history

# Get detailed results for a specific search
python hiringagent/cli/profile_search_cli.py get 123

# Find people with similar skills
python hiringagent/cli/profile_search_cli.py similar "Python,Django,PostgreSQL" --location "New York"

# Analyze search patterns
python hiringagent/cli/profile_search_cli.py analyze
```

### Using the Python API

```python
from hiringagent.services.profile_search_service import ProfileSearchService

# Initialize the service
service = ProfileSearchService()

# Perform a comprehensive search
result = service.search_and_store_profiles(
    name="Linus Torvalds",
    skills=["Linux", "C", "Git"],
    location="Finland"
)

print(f"Found {result['total_profiles']} profiles")
print(f"Confidence score: {result['confidence_score']:.1f}")

# Get the detailed results
search_data = service.get_search_by_id(result['search_id'])

# Clean up
service.close()
```

## Architecture

### Components

1. **GoogleProfileCrawler** (`hiringagent/crawlers/google_crawler.py`)
   - Core crawler that performs Google searches
   - Extracts and validates profile URLs
   - Scrapes information from discovered profiles

2. **ProfileSearchService** (`hiringagent/services/profile_search_service.py`)
   - High-level service layer
   - Database integration
   - Search result storage and retrieval

3. **Database Models** (`hiringagent/database/models.py`)
   - `ProfileSearchResult`: Stores individual search sessions
   - `Developer`: Enhanced with Google profile data fields

4. **CLI Interface** (`hiringagent/cli/profile_search_cli.py`)
   - Command-line tool for interactive usage
   - Multiple output formats (summary, JSON)

### Search Strategy

The system uses a multi-pronged search approach:

1. **Name Variations**: Generates multiple name formats
   - Full name: "John Smith"
   - First + Last: "John Smith"
   - Initial + Last: "J. Smith"
   - Username formats: "johnsmith", "john.smith"

2. **Platform-Specific Searches**:
   - GitHub: `"Name" site:github.com`
   - LinkedIn: `"Name" site:linkedin.com/in`
   - General: `"Name" developer profile`

3. **Context-Enhanced Queries**:
   - Company: `"Name" "Company" developer`
   - Skills: `"Name" Python developer`
   - Location: `"Name" developer "Location"`

### Profile Extraction

Each platform has specialized extraction logic:

- **GitHub**: Bio, repositories, stats, activity patterns
- **LinkedIn**: Job titles, company info (limited due to anti-scraping)
- **StackOverflow**: Reputation, badges, top technologies
- **Personal Sites**: Contact info, project descriptions

## Database Schema

### ProfileSearchResult Table
```sql
- id: Primary key
- search_query: Generated query string
- target_name: Person's name being searched
- target_company: Optional company context
- target_skills: JSON array of skills
- target_location: Optional location
- total_profiles_found: Count of discovered profiles
- github_profiles: JSON array of GitHub profiles
- linkedin_profiles: JSON array of LinkedIn profiles
- twitter_profiles: JSON array of Twitter profiles
- stackoverflow_profiles: JSON array of StackOverflow profiles
- personal_profiles: JSON array of personal websites
- other_profiles: JSON object with other platform profiles
- confidence_score: Overall confidence in results
- most_likely_profiles: JSON array of top 5 profiles
- extracted_information: JSON object with all extracted data
- search_timestamp: When the search was performed
```

### Enhanced Developer Table
```sql
- google_search_profiles: JSON of all discovered profiles
- profile_confidence_scores: JSON of confidence scores per profile
- aggregated_profile_data: JSON of aggregated cross-platform data
- last_google_search: Timestamp of last search
```

## Configuration

### Rate Limiting
```python
crawler = GoogleProfileCrawler(delay=2.0)  # 2 second delay between requests
```

### Database Connection
Update `hiringagent/config.py`:
```python
DATABASE_URI = "postgresql://user:password@localhost:5432/recruitment_db"
```

## Best Practices

### Ethical Usage
- Respects robots.txt when available
- Implements rate limiting (default 2 seconds between requests)
- Only extracts publicly available information
- Provides clear attribution in User-Agent strings

### Performance Optimization
- Limits search queries to prevent API abuse (max 25 queries per search)
- Implements connection pooling for database operations
- Caches results to avoid duplicate searches
- Uses efficient pagination for large result sets

### Privacy Considerations
- Only collects publicly available information
- Stores minimal personal data
- Provides data retention controls
- Implements secure database practices

## Use Cases

1. **Recruitment**: Find comprehensive profiles for potential candidates
2. **Due Diligence**: Verify professional backgrounds
3. **Networking**: Discover professional connections and mutual contacts
4. **Market Research**: Analyze talent distribution and skill patterns
5. **Competitive Intelligence**: Research team compositions at target companies

## Example Output

### Search Summary
```
✅ Search completed successfully!
   Search ID: 42
   Total Profiles Found: 8
   Overall Confidence Score: 87.3/100

📊 Profile Summary:
   Github: 2 profiles
   Linkedin: 1 profiles
   Stackoverflow: 1 profiles
   Personal: 2 profiles

👤 Potential Names Found:
   • Linus Torvalds
   • Linus Benedict Torvalds

🔧 Technologies/Skills Detected:
   • Linux
   • C
   • Git
   • Kernel
   • Operating Systems
```

### Detailed Profile Information
```json
{
  "github": {
    "url": "https://github.com/torvalds",
    "name": "Linus Torvalds",
    "bio": "Creator of Linux and Git",
    "stats": {"repositories": 5, "followers": 180000},
    "repositories": ["linux", "test-tlb", "libdc-for-dirk"]
  },
  "stackoverflow": {
    "url": "https://stackoverflow.com/users/63550/linus-torvalds",
    "reputation": "2,143",
    "top_tags": ["linux", "kernel", "c", "git"]
  }
}
```

## Troubleshooting

### Common Issues

1. **No Results Found**
   - Try different name variations
   - Add company or location context
   - Check if the person has public profiles

2. **Low Confidence Scores**
   - Very common names may return many false positives
   - Use additional context (company, skills, location)

3. **Rate Limiting**
   - Increase delay between requests
   - Reduce number of search queries generated

4. **Database Connection Issues**
   - Verify DATABASE_URI configuration
   - Ensure PostgreSQL is running
   - Check database permissions

### Debugging
Enable verbose logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## API Reference

### GoogleProfileCrawler

#### search_person_profiles(name, company=None, skills=None, location=None, additional_terms=None)
Performs comprehensive Google search for person profiles.

**Parameters:**
- `name` (str): Full name of the person
- `company` (str, optional): Company name for context
- `skills` (List[str], optional): List of relevant skills
- `location` (str, optional): Location for geographic context
- `additional_terms` (List[str], optional): Extra search terms

**Returns:** Dictionary with discovered profiles by type

#### extract_profile_information(profile_urls)
Extracts detailed information from discovered profile URLs.

**Parameters:**
- `profile_urls` (Dict): Profile URLs organized by type

**Returns:** Dictionary with extracted information for each profile

### ProfileSearchService

#### search_and_store_profiles(name, company=None, skills=None, location=None, additional_terms=None)
High-level method that performs search and stores results in database.

**Returns:** Dictionary with success status, search ID, and summary

#### get_search_history(name=None, limit=10)
Retrieves search history, optionally filtered by name.

#### analyze_search_patterns()
Analyzes patterns across all stored searches.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Disclaimer

This tool is designed for legitimate professional purposes such as recruitment and networking. Users are responsible for ensuring compliance with applicable laws and website terms of service. The tool only accesses publicly available information and respects standard web crawling practices.