#!/usr/bin/env python3
"""
Test script to verify file upload functionality
"""

import requests
import json
from pathlib import Path

# Configuration
API_URL = "http://localhost:8000/api/v1"
UPLOAD_ENDPOINT = f"{API_URL}/extractions"

def create_test_file():
    """Create a test file for upload"""
    test_content = """
    John Doe
    Email: john.doe@example.com
    Phone: (555) 123-4567
    LinkedIn: linkedin.com/in/johndoe

    PROFESSIONAL SUMMARY
    Experienced software engineer with 5+ years in full-stack development.

    SKILLS
    - Python, JavaScript, React, FastAPI
    - Database Design, REST APIs
    - DevOps, Docker, Kubernetes

    EXPERIENCE
    Software Engineer at Tech Company
    January 2022 - Present
    - Developed and maintained multiple web applications
    - Led team of 3 developers

    EDUCATION
    Bachelor of Science in Computer Science
    University of Technology, 2019
    """

    # Create test.txt file
    test_file_path = Path("test_resume.txt")
    with open(test_file_path, "w") as f:
        f.write(test_content)

    return test_file_path

def test_file_upload():
    """Test the file upload endpoint"""
    print("🧪 Testing File Upload...\n")

    # Create test file
    test_file = create_test_file()
    print(f"✓ Created test file: {test_file}\n")

    # Prepare upload data
    files = {'file': open(test_file, 'rb')}
    data = {'document_type': 'resume'}

    try:
        # Make upload request
        print(f"📤 Uploading to {UPLOAD_ENDPOINT}...")
        response = requests.post(UPLOAD_ENDPOINT, files=files, data=data, timeout=10)

        print(f"Response Status: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}\n")

        if response.status_code == 200:
            result = response.json()
            print("✅ Upload Successful!")
            print(f"\nExtraction Response:")
            print(json.dumps(result, indent=2))

            extraction_id = result.get('id')
            print(f"\n📋 Extraction ID: {extraction_id}")
            print(f"📊 Status: {result.get('status')}")
            print(f"📄 Document Type: {result.get('document_type')}")

            return extraction_id
        else:
            print(f"❌ Upload Failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return None

    except Exception as e:
        print(f"❌ Error during upload: {str(e)}")
        return None
    finally:
        files['file'].close()
        # Clean up test file
        if test_file.exists():
            test_file.unlink()

def check_extraction_status(extraction_id):
    """Check the status of an extraction"""
    if not extraction_id:
        print("⚠️  No extraction ID provided, skipping status check")
        return

    print(f"\n🔍 Checking extraction status for ID: {extraction_id}")

    try:
        status_url = f"{API_URL}/extractions/{extraction_id}"
        response = requests.get(status_url, timeout=10)

        if response.status_code == 200:
            result = response.json()
            print(f"✓ Status: {result.get('status')}")
            if result.get('extraction_result'):
                print(f"✓ Extraction Result Available:")
                print(json.dumps(result.get('extraction_result'), indent=2))
            if result.get('error_message'):
                print(f"⚠️  Error: {result.get('error_message')}")
        else:
            print(f"❌ Failed to get status: {response.status_code}")

    except Exception as e:
        print(f"❌ Error checking status: {str(e)}")

if __name__ == "__main__":
    print("=" * 60)
    print("IntelliExtract AI - File Upload Test")
    print("=" * 60 + "\n")

    # Run test
    extraction_id = test_file_upload()

    # Check status
    if extraction_id:
        check_extraction_status(extraction_id)

    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)
