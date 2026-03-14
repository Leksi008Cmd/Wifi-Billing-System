"""M-Pesa payment integration service"""

import requests
import base64
from datetime import datetime
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class MpesaService:
    """M-Pesa Daraja API integration"""
    
    def __init__(self):
        self.consumer_key = settings.MPESA_CONSUMER_KEY
        self.consumer_secret = settings.MPESA_CONSUMER_SECRET
        self.passkey = settings.MPESA_PASSKEY
        self.shortcode = settings.MPESA_SHORTCODE
        self.callback_url = settings.MPESA_CALLBACK_URL
        self.base_url = "https://api.safaricom.co.ke"
        self.access_token = None
        self.token_expires_at = None
    
    def get_access_token(self):
        """Get M-Pesa API access token"""
        try:
            if self.access_token and self.token_expires_at and timezone.now() < self.token_expires_at:
                return self.access_token
            
            # Get new token
            url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
            credentials = base64.b64encode(
                f"{self.consumer_key}:{self.consumer_secret}".encode()
            ).decode()
            
            headers = {
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/json"
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            self.access_token = data["access_token"]
            
            # Token expires in 1 hour (3600 seconds)
            self.token_expires_at = timezone.now() + timezone.timedelta(seconds=3500)
            
            return self.access_token
            
        except Exception as e:
            logger.error(f"Failed to get M-Pesa access token: {str(e)}")
            raise Exception(f"Authentication failed: {str(e)}")
    
    def initiate_stk_push(self, phone_number, amount, account_reference, transaction_desc):
        """Initiate M-Pesa STK Push"""
        try:
            access_token = self.get_access_token()
            
            # Format phone number (remove leading 0 and add 254)
            if phone_number.startswith('0'):
                phone_number = "254" + phone_number[1:]
            
            # Generate timestamp
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            
            # Generate password
            password_str = f"{self.shortcode}{self.passkey}{timestamp}"
            password = base64.b64encode(password_str.encode()).decode()
            
            # Prepare request
            url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "BusinessShortCode": self.shortcode,
                "Password": password,
                "Timestamp": timestamp,
                "TransactionType": "CustomerPayBillOnline",
                "Amount": int(amount),
                "PartyA": phone_number,
                "PartyB": self.shortcode,
                "PhoneNumber": phone_number,
                "CallBackURL": self.callback_url,
                "AccountReference": account_reference,
                "TransactionDesc": transaction_desc,
                "CallBackURL": self.callback_url
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("ResponseCode") == "0":
                return {
                    "success": True,
                    "merchant_request_id": data["MerchantRequestID"],
                    "checkout_request_id": data["CheckoutRequestID"],
                    "customer_message": data["CustomerMessage"]
                }
            else:
                return {
                    "success": False,
                    "error": data.get("errorMessage", "Unknown error"),
                    "response_code": data.get("ResponseCode")
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"M-Pesa STK Push request failed: {str(e)}")
            return {
                "success": False,
                "error": f"Network error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"M-Pesa STK Push error: {str(e)}")
            return {
                "success": False,
                "error": f"Processing error: {str(e)}"
            }
    
    def check_transaction_status(self, checkout_request_id):
        """Check M-Pesa transaction status"""
        try:
            access_token = self.get_access_token()
            
            # Generate timestamp
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            
            # Generate password
            password_str = f"{self.shortcode}{self.passkey}{timestamp}"
            password = base64.b64encode(password_str.encode()).decode()
            
            # Prepare request
            url = f"{self.base_url}/mpesa/stkpushquery/v1/query"
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "BusinessShortCode": self.shortcode,
                "Password": password,
                "Timestamp": timestamp,
                "CheckoutRequestID": checkout_request_id,
                "OriginatorConversationID": "",
                "TransactionType": "CustomerPayBillOnline"
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("ResponseCode") == "0":
                result_code = data.get("Result", {}).get("ResultCode")
                result_desc = data.get("Result", {}).get("ResultDesc")
                
                if result_code == "0":
                    return {
                        "success": True,
                        "status": "completed",
                        "mpesa_receipt": data.get("Result", {}).get("MpesaReceiptNumber"),
                        "transaction_date": data.get("Result", {}).get("TransactionDate"),
                        "phone_number": data.get("Result", {}).get("PhoneNumber"),
                        "amount": data.get("Result", {}).get("TransactionAmount"),
                        "description": result_desc
                    }
                else:
                    return {
                        "success": False,
                        "status": "failed",
                        "error": result_desc,
                        "result_code": result_code
                    }
            else:
                return {
                    "success": False,
                    "error": data.get("errorMessage", "Unknown error"),
                    "response_code": data.get("ResponseCode")
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"M-Pesa status check request failed: {str(e)}")
            return {
                "success": False,
                "error": f"Network error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"M-Pesa status check error: {str(e)}")
            return {
                "success": False,
                "error": f"Processing error: {str(e)}"
            }
    
    def process_callback(self, callback_data):
        """Process M-Pesa callback data"""
        try:
            # Extract callback data
            body = callback_data.get("Body", {})
            stk_callback = body.get("stkCallback", {})
            
            merchant_request_id = stk_callback.get("MerchantRequestID")
            checkout_request_id = stk_callback.get("CheckoutRequestID")
            result_code = stk_callback.get("ResultCode")
            result_desc = stk_callback.get("ResultDesc")
            
            if result_code == "0":
                # Successful transaction
                callback_metadata = stk_callback.get("CallbackMetadata", {})
                metadata_items = callback_metadata.get("Item", [])
                
                # Extract transaction details
                mpesa_receipt = None
                amount = None
                phone_number = None
                transaction_date = None
                
                for item in metadata_items:
                    name = item.get("Name")
                    value = item.get("Value")
                    
                    if name == "MpesaReceiptNumber":
                        mpesa_receipt = value
                    elif name == "Amount":
                        amount = value
                    elif name == "PhoneNumber":
                        phone_number = value
                    elif name == "TransactionDate":
                        transaction_date = value
                
                return {
                    "success": True,
                    "merchant_request_id": merchant_request_id,
                    "checkout_request_id": checkout_request_id,
                    "mpesa_receipt": mpesa_receipt,
                    "amount": amount,
                    "phone_number": phone_number,
                    "transaction_date": transaction_date,
                    "result_desc": result_desc
                }
            else:
                # Failed transaction
                return {
                    "success": False,
                    "merchant_request_id": merchant_request_id,
                    "checkout_request_id": checkout_request_id,
                    "error": result_desc,
                    "result_code": result_code
                }
                
        except Exception as e:
            logger.error(f"M-Pesa callback processing error: {str(e)}")
            return {
                "success": False,
                "error": f"Callback processing error: {str(e)}"
            }
    
    def validate_phone_number(self, phone_number):
        """Validate Kenyan phone number"""
        if not phone_number:
            return False, "Phone number is required"
        
        # Remove spaces and dashes
        phone_number = phone_number.replace(" ", "").replace("-", "")
        
        # Check if it starts with 07 and has 10 digits
        if phone_number.startswith("07") and len(phone_number) == 10:
            return True, phone_number
        
        # Check if it starts with 254 and has 12 digits
        if phone_number.startswith("254") and len(phone_number) == 12:
            return True, phone_number
        
        # Check if it starts with +254 and has 13 digits
        if phone_number.startswith("+254") and len(phone_number) == 13:
            return True, phone_number[1:]  # Remove +
        
        return False, "Invalid Kenyan phone number format"
    
    def format_phone_number(self, phone_number):
        """Format phone number for M-Pesa API"""
        is_valid, formatted = self.validate_phone_number(phone_number)
        
        if not is_valid:
            raise ValueError("Invalid phone number")
        
        # Convert to international format (254...)
        if formatted.startswith("07"):
            return "254" + formatted[1:]
        elif formatted.startswith("+254"):
            return formatted[1:]
        else:
            return formatted


# M-Pesa callback handler
def handle_mpesa_callback(request):
    """Handle M-Pesa callback from Safaricom"""
    try:
        callback_data = request.data
        mpesa_service = MpesaService()
        
        # Process the callback
        result = mpesa_service.process_callback(callback_data)
        
        if result["success"]:
            # Find the transaction and update it
            from billing.models import Transaction
            
            try:
                transaction = Transaction.objects.get(
                    callback_data__checkout_request_id=result["checkout_request_id"]
                )
                
                # Update transaction
                transaction.status = "completed"
                transaction.mpesa_transaction_id = result["mpesa_receipt"]
                transaction.callback_data = callback_data
                
                # Create subscription if not exists
                if not transaction.subscription:
                    from billing.models import InternetPlan, Subscription
                    from django.utils import timezone
                    
                    # Get plan from transaction amount (you might need to improve this logic)
                    plan = InternetPlan.objects.filter(price=transaction.amount).first()
                    if plan:
                        subscription = Subscription.objects.create(
                            user=transaction.user,
                            plan=plan,
                            status="active",
                            starts_at=timezone.now(),
                            expires_at=timezone.now() + timezone.timedelta(minutes=plan.duration_minutes)
                        )
                        transaction.subscription = subscription
                
                transaction.save()
                
                logger.info(f"M-Pesa transaction {transaction.id} completed successfully")
                
            except Transaction.DoesNotExist:
                logger.error(f"Transaction not found for checkout request ID: {result['checkout_request_id']}")
                return False, "Transaction not found"
        else:
            # Handle failed transaction
            try:
                transaction = Transaction.objects.get(
                    callback_data__checkout_request_id=result["checkout_request_id"]
                )
                transaction.status = "failed"
                transaction.callback_data = callback_data
                transaction.save()
                
                logger.info(f"M-Pesa transaction {transaction.id} failed: {result['error']}")
                
            except Transaction.DoesNotExist:
                logger.error(f"Transaction not found for failed checkout request ID: {result['checkout_request_id']}")
                return False, "Transaction not found"
        
        return True, "Callback processed successfully"
        
    except Exception as e:
        logger.error(f"M-Pesa callback processing failed: {str(e)}")
        return False, str(e)
