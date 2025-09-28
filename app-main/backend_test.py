import requests
import sys
import os
import io
from datetime import datetime
from PIL import Image
import base64

class EcoSortAPITester:
    def __init__(self, base_url="https://eco-segregator.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {}
        
        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, timeout=60)
                else:
                    headers['Content-Type'] = 'application/json'
                    response = requests.post(url, json=data, headers=headers, timeout=60)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {str(response_data)[:200]}...")
                    return True, response_data
                except:
                    return True, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:300]}...")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def create_test_image(self):
        """Create a simple test image for classification"""
        # Create a simple colored image that could represent waste material
        img = Image.new('RGB', (300, 300), color='silver')  # Silver color for metal-like appearance
        
        # Add some texture/pattern to make it more realistic
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        
        # Draw some lines to simulate metal texture
        for i in range(0, 300, 20):
            draw.line([(i, 0), (i, 300)], fill='gray', width=2)
        for i in range(0, 300, 20):
            draw.line([(0, i), (300, i)], fill='lightgray', width=1)
            
        # Save to bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG', quality=85)
        img_bytes.seek(0)
        return img_bytes

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        success, response = self.run_test(
            "Root API Endpoint",
            "GET",
            "",
            200
        )
        return success

    def test_recycle_values(self):
        """Test getting recycle values"""
        success, response = self.run_test(
            "Get Recycle Values",
            "GET", 
            "recycle-values",
            200
        )
        
        if success and isinstance(response, dict):
            # Verify response structure
            if 'values' in response and 'currency' in response:
                print(f"   Found {len(response['values'])} material types")
                print(f"   Currency: {response['currency']}")
                return True
            else:
                print("   ❌ Invalid response structure")
                return False
        return success

    def test_classifications_history(self):
        """Test getting classification history"""
        success, response = self.run_test(
            "Get Classifications History",
            "GET",
            "classifications", 
            200
        )
        
        if success:
            if isinstance(response, list):
                print(f"   Found {len(response)} historical classifications")
                return True
            else:
                print("   ❌ Expected list response")
                return False
        return success

    def test_image_classification(self):
        """Test waste classification with image upload"""
        print("\n🔍 Testing Image Classification with Gemini...")
        
        # Create test image
        test_image = self.create_test_image()
        
        # Prepare file upload
        files = {
            'file': ('test_waste.jpg', test_image, 'image/jpeg')
        }
        
        success, response = self.run_test(
            "Classify Waste Image",
            "POST",
            "classify",
            200,
            files=files
        )
        
        if success and isinstance(response, dict):
            # Verify response structure
            if response.get('success') and 'classification' in response:
                classification = response['classification']
                print(f"   Material Type: {classification.get('material_type', 'N/A')}")
                print(f"   Confidence: {classification.get('confidence', 0):.2%}")
                print(f"   Recycle Value: ${classification.get('recycle_value', 0):.2f}")
                print(f"   Recommendations: {len(classification.get('recommendations', []))} tips")
                
                # Store classification ID for deletion test
                self.test_classification_id = classification.get('id')
                return True
            else:
                print(f"   ❌ Classification failed: {response.get('error', 'Unknown error')}")
                return False
        return success

    def test_invalid_file_upload(self):
        """Test uploading invalid file type"""
        print("\n🔍 Testing Invalid File Upload...")
        
        # Create a text file instead of image
        text_content = io.BytesIO(b"This is not an image file")
        
        files = {
            'file': ('test.txt', text_content, 'text/plain')
        }
        
        success, response = self.run_test(
            "Upload Invalid File Type",
            "POST", 
            "classify",
            400,  # Expecting 400 Bad Request
            files=files
        )
        
        if success:
            print("   ✅ Correctly rejected invalid file type")
        return success

    def test_large_file_upload(self):
        """Test uploading oversized file"""
        print("\n🔍 Testing Large File Upload...")
        
        # Create a large image (simulate >10MB)
        try:
            large_img = Image.new('RGB', (5000, 5000), color='red')
            img_bytes = io.BytesIO()
            large_img.save(img_bytes, format='JPEG', quality=100)
            img_bytes.seek(0)
            
            # Check if file is actually large enough
            file_size = len(img_bytes.getvalue())
            print(f"   Test file size: {file_size / (1024*1024):.1f} MB")
            
            if file_size > 10 * 1024 * 1024:  # If > 10MB
                files = {
                    'file': ('large_test.jpg', img_bytes, 'image/jpeg')
                }
                
                success, response = self.run_test(
                    "Upload Large File",
                    "POST",
                    "classify", 
                    400,  # Expecting 400 Bad Request
                    files=files
                )
                
                if success:
                    print("   ✅ Correctly rejected oversized file")
                return success
            else:
                print("   ⚠️  Test file not large enough, skipping")
                return True
                
        except Exception as e:
            print(f"   ⚠️  Could not create large test file: {e}")
            return True  # Skip this test

    def test_delete_classification(self):
        """Test deleting a classification"""
        if hasattr(self, 'test_classification_id') and self.test_classification_id:
            success, response = self.run_test(
                "Delete Classification",
                "DELETE",
                f"classifications/{self.test_classification_id}",
                200
            )
            return success
        else:
            print("\n⚠️  Skipping delete test - no classification ID available")
            return True

def main():
    print("🚀 Starting EcoSort API Testing...")
    print("=" * 60)
    
    # Initialize tester
    tester = EcoSortAPITester()
    
    # Run all tests
    tests = [
        tester.test_root_endpoint,
        tester.test_recycle_values,
        tester.test_classifications_history,
        tester.test_image_classification,
        tester.test_invalid_file_upload,
        tester.test_large_file_upload,
        tester.test_delete_classification
    ]
    
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            tester.tests_run += 1
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS")
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())