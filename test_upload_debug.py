#!/usr/bin/env python3
"""
Test script to verify file upload with proper form data
"""

import requests
import json
from pathlib import Path

API_URL = "http://localhost:8000/api/v1"
UPLOAD_ENDPOINT = f"{API_URL}/extractions"

def test_upload():
    """Test file upload with FormData"""
    print("=" * 60)
    print("Testing File Upload with FormData")
    print("=" * 60 + "\n")

    # Create a test file
    test_file_path = Path("test_resume.txt")
    with open(test_file_path, "w") as f:
        f.write("John Doe\nEmail: john@example.com\nPhone: 555-1234\n")

    print(f"✓ Created test file: {test_file_path}\n")

    # Test upload with FormData (like the frontend does)
    print(f"📤 Uploading to: {UPLOAD_ENDPOINT}\n")

    try:
        with open(test_file_path, 'rb') as f:
            files = {'file': f}
            data = {'document_type': 'resume'}

            print("Request Details:")
            print(f"  Method: POST")
            print(f"  URL: {UPLOAD_ENDPOINT}")
            print(f"  File field: 'file'")
            print(f"  Form field 'document_type': 'resume'")
            print(f"  File size: {test_file_path.stat().st_size} bytes\n")

            response = requests.post(
                UPLOAD_ENDPOINT,
                files=files,
                data=data,
                timeout=30
            )

            print(f"Response Status: {response.status_code}")
            print(f"Response Headers:\n{json.dumps(dict(response.headers), indent=2)}\n")

            if response.status_code == 200:
                result = response.json()
                print("✅ UPLOAD SUCCESSFUL!\n")
                print("Response:")
                print(json.dumps(result, indent=2))

                print(f"\n📋 Extraction ID: {result.get('id')}")
                print(f"📊 Status: {result.get('status')}")
                print(f"📄 Document Type: {result.get('document_type')}")

            elif response.status_code == 422:
                print("❌ 422 UNPROCESSABLE ENTITY\n")
                print("This means the form data is malformed.\n")
                print("Response:")
                try:
                    print(json.dumps(response.json(), indent=2))
                except:
                    print(response.text)

                print("\n🔍 Debugging tips:")
                print("1. Ensure 'file' field is present")
                print("2. Ensure 'document_type' field is present")
                print("3. Ensure Content-Type is multipart/form-data")
                print("4. Check that document_type is valid (resume, invoice, medical_report)")

            else:
                print(f"❌ Upload failed with status {response.status_code}\n")
                print("Response:")
                try:
                    print(json.dumps(response.json(), indent=2))
                except:
                    print(response.text)

    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend!")
        print("Make sure backend is running: python -m app.main")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if test_file_path.exists():
            test_file_path.unlink()
            print("\n✓ Cleaned up test file")

if __name__ == "__main__":
    test_upload()
