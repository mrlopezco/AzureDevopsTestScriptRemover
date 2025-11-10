# Azure DevOps Test Case Deletion Script

A Python script to delete test cases from Azure DevOps using the REST API. Features a clean progress bar and detailed deletion report.

## Features

- ✅ Interactive prompt for test case IDs
- 📊 Progress bar with real-time status
- 📋 Detailed deletion report
- 🔐 Comprehensive error handling
- 🐛 Debug mode for troubleshooting

## Prerequisites

- Python 3.7 or higher
- Azure DevOps account with appropriate permissions
- Personal Access Token (PAT) with Test (read & write) scope

## Installation

### 1. Clone or Download the Repository

```bash
git clone <repository-url>
cd test
```

Or download and extract the ZIP file to your desired location.

### 2. Create a Virtual Environment (Recommended)

**Windows:**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- `requests` - For making HTTP requests to Azure DevOps API
- `python-dotenv` - For loading environment variables from .env file
- `tqdm` - For displaying progress bars

## Configuration

### 1. Create a Personal Access Token (PAT)

1. Go to your Azure DevOps organization: `https://dev.azure.com/{your-organization-name}`
2. Click on your profile picture (top right) → **User settings** → **Personal access tokens**
3. Or go directly to: `https://dev.azure.com/{your-org}/_usersSettings/tokens`
4. Click **+ New Token**
5. Configure the token:
   - **Name**: Give it a descriptive name (e.g., "Test Case Deletion Script")
   - **Organization**: Select your organization
   - **Expiration**: Choose expiration date (or set to custom)
   - **Scopes**: Select **Test (read & write)** - `vso.test_write`   !!! Very important to select this!
6. Click **Create**
7. **Important**: Copy the token immediately - you won't be able to see it again!

### 2. Create .env File

Create a file named `.env` in the project root directory with the following content:

```env
AZURE_DEVOPS_ORG=your-organization-name
AZURE_DEVOPS_PROJECT=your-project-name
AZURE_DEVOPS_PAT=your-personal-access-token
```

**Example:**
```env
AZURE_DEVOPS_ORG=contoso
AZURE_DEVOPS_PROJECT=MyProject
AZURE_DEVOPS_PAT=abcd1234efgh5678ijkl9012mnop3456qrst7890uvwx
```

**Important Notes:**
- Do NOT use quotes around the values
- Do NOT include any spaces before or after the `=` sign
- Keep your `.env` file secure and never commit it to version control
- The `.env` file is already included in `.gitignore` (if present)

## Usage

### Basic Usage

1. Make sure your virtual environment is activated
2. Run the script:
   ```bash
   python main.py
   ```
3. When prompted, enter test case IDs separated by commas:
   ```
   Enter test case IDs (comma-separated, e.g., 11264, 13728, 13812): 13815, 13820, 13916
   ```
4. The script will show a progress bar and then display a detailed report

### Command Line Options

```bash
python main.py [OPTIONS]
```

**Options:**
- `--org ORGANIZATION` - Override organization from .env file
- `--project PROJECT` - Override project from .env file
- `--debug` - Enable debug output (shows detailed API requests/responses)

### Examples

**Delete test cases:**
```bash
python main.py
# Enter: 13815, 13820, 13916
```

**Override organization and project:**
```bash
python main.py --org myorg --project myproject
# Enter: 100, 101, 102
```

**Enable debug mode:**
```bash
python main.py --debug
# Enter: 200, 201, 202
```

## Output

### Normal Mode

The script displays:
1. Organization and project information
2. A progress bar showing deletion progress
3. A detailed report with:
   - Successfully deleted test cases
   - Failed deletions with error details
   - Summary statistics

**Example Output:**
```
📍 Organization: contoso
📁 Project: MyProject
🗑️  Deleting 3 test case(s)...

Deleting test cases: 100%|████████████| 3/3 [00:02<00:00, ✓ 13815, ✓ 13820, ✓ 13916]

============================================================
📊 DELETION REPORT
============================================================

✅ Successfully Deleted: 3 test case(s)
   IDs: 13815, 13820, 13916

------------------------------------------------------------
🎉 All test cases deleted successfully!

💡 Tip: Refresh your Azure DevOps page to see the changes.
============================================================
```

### Debug Mode

When using `--debug`, the script shows:
- Full API request URLs
- Request headers and parameters
- Response status codes and bodies
- Detailed error information

## Troubleshooting

### Authentication Error (401)

If you see authentication errors:

1. **Verify your PAT token:**
   - Check that the token in your `.env` file is correct
   - Ensure there are no extra spaces or quotes
   - Make sure the token hasn't expired

2. **Check token permissions:**
   - The token must have **Test (read & write)** scope (`vso.test_write`)
   - Create a new token if needed: `https://dev.azure.com/{org}/_usersSettings/tokens`

3. **Verify organization and project names:**
   - Organization name should match exactly (case-sensitive)
   - Project name should match exactly (case-sensitive)

### Test Cases Not Deleting

If test cases fail to delete:

1. **Check permissions:**
   - Ensure you have permission to delete test cases in the project
   - Verify your account has the necessary project permissions

2. **Verify test case IDs:**
   - Make sure the IDs are correct
   - Test cases must exist in the specified project

3. **Check if test cases are in use:**
   - Test cases linked to active test plans may not be deletable
   - Remove test cases from test plans first

4. **Use debug mode:**
   ```bash
   python main.py --debug
   ```
   This will show detailed error messages from the API

### Other Issues

- **Module not found errors:** Make sure you've installed dependencies: `pip install -r requirements.txt`
- **Python version:** Ensure you're using Python 3.7 or higher: `python --version`
- **Virtual environment:** Make sure your virtual environment is activated

## Important Notes

⚠️ **Warning:**
- Test cases are **permanently deleted** - this action cannot be undone
- There is no recycle bin for test cases
- Make sure you have the correct test case IDs before running the script

📝 **Best Practices:**
- Test with a single test case ID first
- Use debug mode (`--debug`) if you encounter issues
- Keep your `.env` file secure and never share your PAT token
- Regularly rotate your PAT tokens for security

## API Information

- **Endpoint:** `DELETE https://dev.azure.com/{organization}/{project}/_apis/test/testcases/{testCaseId}?api-version=7.1`
- **Required Scope:** `vso.test_write` (Test read & write)
- **Documentation:** [Azure DevOps REST API - Delete Test Case](https://learn.microsoft.com/en-us/rest/api/azure/devops/test/test-cases/delete)

## License

This script is provided as-is for use with Azure DevOps. Please ensure you comply with your organization's policies when using this script.

## Contributing

Feel free to submit issues or pull requests if you find bugs or have suggestions for improvements.

## Support

For issues related to:
- **Azure DevOps API:** Check the [Azure DevOps REST API documentation](https://learn.microsoft.com/en-us/rest/api/azure/devops/)
- **Script bugs:** Open an issue in this repository
- **Authentication:** Verify your PAT token and permissions
