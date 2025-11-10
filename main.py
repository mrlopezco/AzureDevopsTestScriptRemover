#!/usr/bin/env python3
"""
Azure DevOps Test Case Deletion Script

This script deletes test cases from Azure DevOps using the REST API.
It reads configuration from environment variables via a .env file.
"""

import os
import sys
import argparse
import requests
from typing import List, Optional
from dotenv import load_dotenv
from tqdm import tqdm

# Load environment variables from .env file
load_dotenv()


def delete_test_case(
    organization: str,
    project: str,
    test_case_id: int,
    pat_token: str,
    api_version: str = "7.1",
    debug: bool = False
) -> dict:
    """
    Delete a single test case from Azure DevOps.
    
    Args:
        organization: Azure DevOps organization name
        project: Project ID or project name (required)
        test_case_id: Test case ID to delete
        pat_token: Personal Access Token for authentication (base64 encoded)
        api_version: API version to use (default: 7.1)
        debug: If True, print debug information
    
    Returns:
        Dictionary with status information
    """
    # Construct URL - ensure no trailing slashes and proper encoding
    organization = organization.strip().strip('/')
    project = project.strip().strip('/')
    url = f"https://dev.azure.com/{organization}/{project}/_apis/test/testcases/{test_case_id}"
    
    params = {
        "api-version": api_version
    }
    
    headers = {
        "Authorization": f"Basic {pat_token}",
        "Content-Type": "application/json"
    }
    
    try:
        if debug:
            print(f"DELETE {url}")
            print(f"API Version: {api_version}")
            print(f"Headers: {dict(headers)}")
        
        # Make DELETE request explicitly - don't follow redirects that might change method
        # Use session to ensure method is preserved
        session = requests.Session()
        response = session.delete(
            url, 
            headers=headers, 
            params=params,
            allow_redirects=False
        )
        session.close()
        
        if debug:
            print(f"Response Status Code: {response.status_code}")
            if response.text:
                print(f"Response Body: {response.text[:500]}")
        
        # Check if response contains an error message (even with 200 status)
        if response.text:
            try:
                error_data = response.json()
                # Check for Azure DevOps error format
                if isinstance(error_data, dict):
                    if 'value' in error_data and isinstance(error_data['value'], dict):
                        if 'Message' in error_data['value']:
                            error_msg = error_data['value']['Message']
                            return {
                                "status": "error",
                                "test_case_id": test_case_id,
                                "error": error_msg,
                                "error_details": error_data,
                                "status_code": response.status_code
                            }
            except (ValueError, KeyError):
                pass  # Not JSON or doesn't match error format
        
        # Check for errors
        if response.status_code not in [200, 204]:
            error_text = response.text
            
            # Special handling for 401 Unauthorized
            if response.status_code == 401:
                auth_error_msg = "Authentication failed (401 Unauthorized)"
                if not error_text:
                    auth_error_msg += "\nPossible causes:"
                    auth_error_msg += "\n  - PAT token is incorrect or expired"
                    auth_error_msg += "\n  - PAT token doesn't have 'Test (read & write)' scope (vso.test_write)"
                    auth_error_msg += "\n  - PAT token encoding issue"
                else:
                    auth_error_msg += f"\nResponse: {error_text}"
                
                if debug:
                    print(f"\nAuthentication Error: {auth_error_msg}")
                    print(f"Check your .env file - AZURE_DEVOPS_PAT should be a valid Personal Access Token")
                
                return {
                    "status": "error",
                    "test_case_id": test_case_id,
                    "status_code": 401,
                    "error": auth_error_msg,
                    "error_text": error_text if error_text else "Empty response - check PAT token"
                }
            
            # For other errors, only print in debug mode
            if debug:
                print(f"\nUnexpected status code: {response.status_code}")
                print(f"Response text: {error_text}")
            
            # Try to parse error details
            try:
                error_data = response.json()
                return {
                    "status": "error",
                    "test_case_id": test_case_id,
                    "status_code": response.status_code,
                    "error_details": error_data,
                    "error_text": error_text
                }
            except:
                return {
                    "status": "error",
                    "test_case_id": test_case_id,
                    "status_code": response.status_code,
                    "error_text": error_text if error_text else "No error details available"
                }
        
        # 204 No Content is the expected success response
        if response.status_code == 204:
            return {
                "status": "success",
                "test_case_id": test_case_id,
                "status_code": 204
            }
        
        # 200 OK is also valid (but check for errors in body)
        if response.status_code == 200:
            return {
                "status": "success",
                "test_case_id": test_case_id,
                "status_code": 200
            }
        
        return {
            "status": "unknown",
            "test_case_id": test_case_id,
            "status_code": response.status_code,
            "response": response.text
        }
    
    except requests.exceptions.HTTPError as e:
        error_info = {
            "status": "error",
            "test_case_id": test_case_id,
            "error": str(e)
        }
        if e.response is not None:
            error_info["status_code"] = e.response.status_code
            try:
                error_info["error_details"] = e.response.json()
            except:
                error_info["error_text"] = e.response.text
        return error_info
    
    except requests.exceptions.RequestException as e:
        return {
            "status": "error",
            "test_case_id": test_case_id,
            "error": str(e)
        }


def delete_test_cases(
    organization: str,
    project: str,
    test_case_ids: List[int],
    pat_token: str,
    api_version: str = "7.1",
    debug: bool = False,
    show_progress: bool = True
) -> List[dict]:
    """
    Delete multiple test cases from Azure DevOps.
    Since the API only supports deleting one test case at a time,
    this function loops through each ID.
    
    Args:
        organization: Azure DevOps organization name
        project: Project ID or project name
        test_case_ids: List of test case IDs to delete
        pat_token: Personal Access Token for authentication (base64 encoded)
        api_version: API version to use (default: 7.1)
        debug: If True, print debug information
        show_progress: If True, show progress bar
    
    Returns:
        List of result dictionaries for each test case
    """
    results = []
    
    # Use tqdm for progress bar if not in debug mode
    iterator = tqdm(
        test_case_ids,
        desc="Deleting test cases",
        unit="case",
        disable=debug or not show_progress,
        bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]"
    )
    
    for test_case_id in iterator:
        if debug:
            print(f"\nDeleting test case {test_case_id}...")

        result = delete_test_case(
            organization=organization,
            project=project,
            test_case_id=test_case_id,
            pat_token=pat_token,
            api_version=api_version,
            debug=debug
        )
        results.append(result)
        
        # Update progress bar description with status
        if not debug and show_progress:
            if result.get('status') == 'success':
                iterator.set_postfix_str(f"✓ {test_case_id}", refresh=False)
            else:
                iterator.set_postfix_str(f"✗ {test_case_id}", refresh=False)
    
    return results


def encode_pat_token(token: str) -> str:
    """
    Encode Personal Access Token for Basic Authentication.
    Azure DevOps requires the PAT to be base64 encoded with a colon prefix.
    
    Args:
        token: Personal Access Token
    
    Returns:
        Base64 encoded token for Basic auth
    """
    import base64
    # PAT tokens need to be encoded as ":{token}" for Basic auth
    encoded = base64.b64encode(f":{token}".encode()).decode()
    return encoded


def parse_test_case_ids(input_string: str) -> List[int]:
    """
    Parse comma-separated test case IDs from user input.
    
    Args:
        input_string: Comma-separated string of test case IDs
    
    Returns:
        List of test case IDs as integers
    """
    if not input_string.strip():
        return []
    
    # Split by comma and strip whitespace
    ids = [id_str.strip() for id_str in input_string.split(',')]
    
    # Convert to integers, filtering out empty strings
    test_case_ids = []
    for id_str in ids:
        if id_str:  # Skip empty strings
            try:
                test_case_ids.append(int(id_str))
            except ValueError:
                raise ValueError(f"Invalid test case ID: '{id_str}'. Please enter numeric IDs only.")
    
    return test_case_ids


def main():
    """Main function to parse arguments and delete test cases."""
    parser = argparse.ArgumentParser(
        description="Delete test cases from Azure DevOps",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Environment Variables (from .env file):
  AZURE_DEVOPS_ORG: Azure DevOps organization name
  AZURE_DEVOPS_PROJECT: Project ID or project name (required)
  AZURE_DEVOPS_PAT: Personal Access Token with 'Test (read & write)' scope

Example usage:
  python main.py
  python main.py --debug
        """
    )
    
    parser.add_argument(
        "--org",
        type=str,
        help="Azure DevOps organization (overrides AZURE_DEVOPS_ORG env var)"
    )
    
    parser.add_argument(
        "--project",
        type=str,
        help="Azure DevOps project (overrides AZURE_DEVOPS_PROJECT env var)"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug output to troubleshoot issues"
    )
    
    args = parser.parse_args()
    
    # Prompt user for test case IDs
    print("Azure DevOps Test Case Deletion Tool")
    print("=" * 40)
    print()
    
    while True:
        user_input = input("Enter test case IDs (comma-separated, e.g., 11264, 13728, 13812): ").strip()
        
        if not user_input:
            print("Error: Please enter at least one test case ID.")
            continue
        
        try:
            test_case_ids = parse_test_case_ids(user_input)
            if not test_case_ids:
                print("Error: No valid test case IDs found. Please try again.")
                continue
            break
        except ValueError as e:
            print(f"Error: {e}")
            continue
    
    # Get configuration from environment variables or command line arguments
    organization = args.org or os.getenv("AZURE_DEVOPS_ORG")
    project = args.project or os.getenv("AZURE_DEVOPS_PROJECT")
    pat_token = os.getenv("AZURE_DEVOPS_PAT")
    
    # Validate required configuration
    if not organization:
        print("Error: Azure DevOps organization is required.")
        print("Set AZURE_DEVOPS_ORG in .env file or use --org argument")
        sys.exit(1)
    
    if not project:
        print("Error: Azure DevOps project is required.")
        print("Set AZURE_DEVOPS_PROJECT in .env file or use --project argument")
        sys.exit(1)
    
    if not pat_token:
        print("Error: Personal Access Token is required.")
        print("Set AZURE_DEVOPS_PAT in .env file")
        sys.exit(1)
    
    # Encode PAT token for Basic authentication
    encoded_token = encode_pat_token(pat_token)
    
    # Display what will be deleted (only if not in debug mode)
    if not args.debug:
        print(f"\n📍 Organization: {organization}")
        print(f"📁 Project: {project}")
        print(f"🗑️  Deleting {len(test_case_ids)} test case(s)...")
        print()
    
    try:
        results = delete_test_cases(
            organization=organization,
            project=project,
            test_case_ids=test_case_ids,
            pat_token=encoded_token,
            debug=args.debug,
            show_progress=not args.debug
        )
        
        # Process results for report
        success_count = 0
        failed_count = 0
        successful_ids = []
        failed_ids = []
        auth_errors = []
        other_errors = []
        
        for result in results:
            test_case_id = result.get('test_case_id', 'Unknown')
            status = result.get('status', 'unknown')
            status_code = result.get('status_code', 0)
            
            if status == "success" and status_code in [200, 204]:
                success_count += 1
                successful_ids.append(test_case_id)
            else:
                failed_count += 1
                failed_ids.append(test_case_id)
                
                if status_code == 401:
                    auth_errors.append({
                        'id': test_case_id,
                        'error': result.get('error', 'Authentication failed')
                    })
                else:
                    error_msg = result.get('error', 'Unknown error')
                    if 'error_details' in result:
                        error_details = result['error_details']
                        if isinstance(error_details, dict):
                            if 'value' in error_details and isinstance(error_details['value'], dict):
                                if 'Message' in error_details['value']:
                                    error_msg = error_details['value']['Message']
                    other_errors.append({
                        'id': test_case_id,
                        'error': error_msg,
                        'status_code': status_code
                    })
        
        # Print final report
        print("\n" + "=" * 60)
        print("📊 DELETION REPORT")
        print("=" * 60)
        
        # Success summary
        if success_count > 0:
            print(f"\n✅ Successfully Deleted: {success_count} test case(s)")
            if len(successful_ids) <= 10:
                print(f"   IDs: {', '.join(map(str, successful_ids))}")
            else:
                print(f"   IDs: {', '.join(map(str, successful_ids[:10]))} ... and {len(successful_ids) - 10} more")
        
        # Failure summary
        if failed_count > 0:
            print(f"\n❌ Failed to Delete: {failed_count} test case(s)")
            if len(failed_ids) <= 10:
                print(f"   IDs: {', '.join(map(str, failed_ids))}")
            else:
                print(f"   IDs: {', '.join(map(str, failed_ids[:10]))} ... and {len(failed_ids) - 10} more")
        
        # Detailed error information
        if auth_errors:
            print(f"\n🔐 Authentication Errors ({len(auth_errors)}):")
            print("   Your PAT token may be incorrect, expired, or missing required permissions.")
            print("   Required scope: Test (read & write) - vso.test_write")
            print("   Create/update token at: https://dev.azure.com/{org}/_usersSettings/tokens")
            if args.debug:
                for err in auth_errors:
                    print(f"   • Test Case {err['id']}: {err['error']}")
        
        if other_errors:
            print(f"\n⚠️  Other Errors ({len(other_errors)}):")
            for err in other_errors[:5]:  # Show first 5 errors
                print(f"   • Test Case {err['id']}: {err['error']}")
            if len(other_errors) > 5:
                print(f"   ... and {len(other_errors) - 5} more errors (use --debug for details)")
        
        # Final status
        print("\n" + "-" * 60)
        if success_count == len(test_case_ids):
            print("🎉 All test cases deleted successfully!")
            print("\n💡 Tip: Refresh your Azure DevOps page to see the changes.")
        elif success_count > 0:
            print(f"⚠️  Partial success: {success_count}/{len(test_case_ids)} deleted")
        else:
            print("❌ No test cases were deleted. Please check the errors above.")
        
        print("=" * 60)
    
    except Exception as e:
        print(f"\n✗ Error deleting test cases: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
