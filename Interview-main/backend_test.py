import requests
import sys
import json
import io
from datetime import datetime
from pathlib import Path

class InterviewPrepAPITester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} - {name}")
        if details:
            print(f"   Details: {details}")

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)
        
        if files:
            # Remove Content-Type for multipart/form-data
            test_headers.pop('Content-Type', None)

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                if files:
                    response = requests.post(url, data=data, files=files, headers=test_headers)
                else:
                    response = requests.post(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}, Expected: {expected_status}"
            
            if not success:
                try:
                    error_detail = response.json().get('detail', 'No error detail')
                    details += f", Error: {error_detail}"
                except:
                    details += f", Response: {response.text[:200]}"
            
            self.log_test(name, success, details)
            
            if success:
                try:
                    return True, response.json()
                except:
                    return True, {}
            else:
                return False, {}

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_signup(self, email, password):
        """Test user signup"""
        success, response = self.run_test(
            "User Signup",
            "POST",
            "auth/signup",
            200,
            data={"email": email, "password": password}
        )
        
        if success and 'token' in response:
            self.token = response['token']
            self.user_id = response.get('user', {}).get('id')
            return True
        return False

    def test_signup_duplicate_email(self, email, password):
        """Test signup with duplicate email"""
        return self.run_test(
            "Signup Duplicate Email",
            "POST",
            "auth/signup",
            400,
            data={"email": email, "password": password}
        )

    def test_login(self, email, password):
        """Test user login"""
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data={"email": email, "password": password}
        )
        
        if success and 'token' in response:
            self.token = response['token']
            self.user_id = response.get('user', {}).get('id')
            return True
        return False

    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        return self.run_test(
            "Login Invalid Credentials",
            "POST",
            "auth/login",
            401,
            data={"email": "invalid@test.com", "password": "wrongpassword"}
        )

    def create_test_pdf(self, content="Test PDF content for interview prep testing."):
        """Create a simple test PDF file"""
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter
            
            buffer = io.BytesIO()
            p = canvas.Canvas(buffer, pagesize=letter)
            p.drawString(100, 750, content)
            p.save()
            buffer.seek(0)
            return buffer
        except ImportError:
            # Fallback: create a minimal PDF-like file
            pdf_content = f"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj

4 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
100 700 Td
({content}) Tj
ET
endstream
endobj

xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000206 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
300
%%EOF"""
            return io.BytesIO(pdf_content.encode())

    def test_upload_resume(self):
        """Test resume upload"""
        pdf_buffer = self.create_test_pdf("This is a test resume with relevant experience in software development.")
        
        files = {'file': ('test_resume.pdf', pdf_buffer, 'application/pdf')}
        data = {'type': 'resume'}
        
        return self.run_test(
            "Upload Resume",
            "POST",
            "documents/upload",
            200,
            data=data,
            files=files
        )

    def test_upload_jd(self):
        """Test job description upload"""
        pdf_buffer = self.create_test_pdf("Job Description: Senior Software Engineer position requiring Python, FastAPI, and React experience.")
        
        files = {'file': ('test_jd.pdf', pdf_buffer, 'application/pdf')}
        data = {'type': 'jd'}
        
        return self.run_test(
            "Upload Job Description",
            "POST",
            "documents/upload",
            200,
            data=data,
            files=files
        )

    def test_upload_invalid_file_type(self):
        """Test upload with invalid file type"""
        files = {'file': ('test.txt', io.StringIO("This is not a PDF"), 'text/plain')}
        data = {'type': 'resume'}
        
        return self.run_test(
            "Upload Invalid File Type",
            "POST",
            "documents/upload",
            400,
            data=data,
            files=files
        )

    def test_list_documents(self):
        """Test listing documents"""
        success, response = self.run_test(
            "List Documents",
            "GET",
            "documents/list",
            200
        )
        
        if success:
            print(f"   Found {len(response)} documents")
            return True, response
        return False, []

    def test_delete_document(self, doc_id):
        """Test document deletion"""
        return self.run_test(
            "Delete Document",
            "DELETE",
            f"documents/{doc_id}",
            200
        )

    def test_start_chat(self):
        """Test starting chat session"""
        success, response = self.run_test(
            "Start Chat Session",
            "POST",
            "chat/start",
            200,
            data={}
        )
        
        if success and 'questions' in response:
            print(f"   Generated {len(response['questions'])} questions")
            return True, response['questions']
        return False, []

    def test_start_chat_missing_documents(self):
        """Test starting chat without required documents"""
        return self.run_test(
            "Start Chat Missing Documents",
            "POST",
            "chat/start",
            400,
            data={}
        )

    def test_chat_query(self, message="I have 5 years of experience in Python development and have worked with FastAPI and React."):
        """Test chat query"""
        success, response = self.run_test(
            "Chat Query",
            "POST",
            "chat/query",
            200,
            data={"message": message}
        )
        
        if success:
            score = response.get('score', 'N/A')
            print(f"   Received score: {score}/10")
            return True, response
        return False, {}

    def test_unauthorized_access(self):
        """Test unauthorized access"""
        original_token = self.token
        self.token = None
        
        success, _ = self.run_test(
            "Unauthorized Access",
            "GET",
            "documents/list",
            401
        )
        
        self.token = original_token
        return success

    def run_full_test_suite(self):
        """Run complete test suite"""
        print("🚀 Starting AI Interview Prep API Test Suite")
        print("=" * 60)
        
        # Test basic connectivity
        self.test_root_endpoint()
        
        # Test authentication
        test_email = f"test_{datetime.now().strftime('%H%M%S')}@example.com"
        test_password = "TestPass123!"
        
        # Test signup
        if not self.test_signup(test_email, test_password):
            print("❌ Signup failed, stopping tests")
            return False
        
        # Test duplicate signup
        self.test_signup_duplicate_email(test_email, test_password)
        
        # Test login
        self.test_login(test_email, test_password)
        
        # Test invalid login
        self.test_login_invalid_credentials()
        
        # Test unauthorized access
        self.test_unauthorized_access()
        
        # Test document operations
        self.test_upload_resume()
        self.test_upload_jd()
        self.test_upload_invalid_file_type()
        
        # Test document listing
        success, documents = self.test_list_documents()
        
        # Test chat without documents (should fail first)
        self.test_start_chat_missing_documents()
        
        # Upload documents for chat testing
        self.test_upload_resume()
        self.test_upload_jd()
        
        # Test chat functionality
        success, questions = self.test_start_chat()
        if success:
            self.test_chat_query()
        
        # Test document deletion
        success, documents = self.test_list_documents()
        if success and documents:
            for doc in documents[:1]:  # Delete first document only
                self.test_delete_document(doc['id'])
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed. Check details above.")
            return False

def main():
    tester = InterviewPrepAPITester()
    success = tester.run_full_test_suite()
    
    # Save detailed results
    results_file = "/app/backend_test_results.json"
    with open(results_file, 'w') as f:
        json.dump({
            "summary": {
                "total_tests": tester.tests_run,
                "passed_tests": tester.tests_passed,
                "success_rate": f"{(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "0%",
                "timestamp": datetime.now().isoformat()
            },
            "detailed_results": tester.test_results
        }, f, indent=2)
    
    print(f"\n📄 Detailed results saved to: {results_file}")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())