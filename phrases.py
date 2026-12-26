"""Approved copy. All outbound automated customer messages come from here."""

LANG = ["en", "hi", "hinglish", "ta"]
P = {
    "hello": [
        "Hi! This is Dellivery for {brand}.",
        "नमस्ते! {brand} के लिए Dellivery से संदेश है।",
        "Hi! {brand} ke liye Dellivery se message hai.",
        "வணக்கம்! {brand} சார்பாக Dellivery பேசுகிறோம்.",
    ],
    "formal": [
        "Hello. This is Dellivery regarding your {brand} order.",
        "नमस्कार। आपके {brand} ऑर्डर के बारे में Dellivery से संदेश है।",
        "Namaste. Aapke {brand} order ke liye Dellivery se sampark kar rahe hain.",
        "வணக்கம். உங்கள் {brand} ஆர்டர் குறித்து Dellivery தொடர்பு கொள்கிறது.",
    ],
    "CUSTOMER_NOT_REACHABLE": [
        "We missed you. When can we try again?",
        "आपसे संपर्क नहीं हुआ। दोबारा कब आएँ?",
        "Aapse contact nahi hua. Dobara kab aayein?",
        "உங்களைத் தொடர்பு கொள்ள முடியவில்லை. மீண்டும் எப்போது வரலாம்?",
    ],
    "FUTURE_DELIVERY_REQUESTED": [
        "You asked for a later delivery. Which day and time suit you?",
        "आपने बाद में डिलीवरी मांगी थी। कौन सा दिन और समय ठीक है?",
        "Aapne baad mein delivery maangi thi. Kaunsa din aur time theek hai?",
        "பிறகு வரச் சொன்னீர்கள். எந்த நாள், எந்த நேரம் வசதியாக இருக்கும்?",
    ],
    "CUSTOMER_REFUSED": [
        "The delivery was declined. Should we try again or return it?",
        "डिलीवरी मना की गई थी। फिर से भेजें या वापस करें?",
        "Delivery refuse hui thi. Phir se bhejein ya return karein?",
        "டெலிவரி மறுக்கப்பட்டது. மீண்டும் வரலாமா அல்லது திருப்பி அனுப்பவா?",
    ],
    "COD_NOT_READY": [
        "Cash wasn't ready. Would you like to pay online or pick a new slot?",
        "नकद तैयार नहीं था। ऑनलाइन भुगतान करेंगे या नया समय चुनेंगे?",
        "Cash ready nahi tha. Online pay karna hai ya naya slot chahiye?",
        "பணம் தயாராக இல்லை. ஆன்லைனில் செலுத்தவா அல்லது வேறு நேரம் வேண்டுமா?",
    ],
    "ADDRESS_ISSUE": [
        "Please send the house number and street, nearby landmark and 6-digit PIN.",
        "कृपया मकान नंबर, सड़क, पास की पहचान और 6 अंकों का पिनकोड भेजें।",
        "House number, street, landmark aur 6 digit ka pincode bhejiye.",
        "வீட்டு எண், தெரு, அருகிலுள்ள அடையாளம் மற்றும் 6 இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.",
    ],
    "slot": [
        "Choose morning, afternoon or evening, today through {end} (no Sundays).",
        "आज से {end} तक सुबह, दोपहर या शाम चुनें। रविवार बंद है।",
        "Aaj se {end} tak subah, dopahar ya shaam chuniye. Sunday band hai.",
        "இன்று முதல் {end} வரை காலை, மதியம் அல்லது மாலை தேர்வு செய்யவும். ஞாயிறு விடுமுறை.",
    ],
    "invalid": [
        "That date isn't available.",
        "उस दिन डिलीवरी नहीं हो सकती।",
        "Woh date available nahi hai.",
        "அந்த நாள் கிடைக்கவில்லை.",
    ],
    "pin": [
        "Please send a valid, serviceable 6-digit pincode.",
        "कृपया सेवा क्षेत्र का सही 6 अंकों का पिनकोड भेजें।",
        "Service area ka valid 6 digit pincode bhejiye.",
        "சேவை உள்ள பகுதியின் சரியான 6 இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.",
    ],
    "landmark": [
        "What is the nearest landmark?",
        "पास की कोई पहचान बताएं।",
        "Paas ka landmark batayein.",
        "அருகிலுள்ள அடையாளம் என்ன?",
    ],
    "reattempt": [
        "Deliver on {date} in the {slot}?",
        "{date} को {slot} में भेजें?",
        "{date} ko {slot} mein bhejein?",
        "{date} அன்று {slot} டெலிவரி செய்யலாமா?",
    ],
    "address_update": [
        "Change address to {where}?",
        "पता बदलकर {where} करें?",
        "Address {where} kar dein?",
        "முகவரியை {where} என மாற்றலாமா?",
    ],
    "prepaid": [
        "Switch to prepaid so Dellivery can send a payment link?",
        "भुगतान लिंक के लिए प्रीपेड करें?",
        "Payment link ke liye prepaid kar dein?",
        "பணம் செலுத்தும் இணைப்பைப் பெற முன்பணம் முறைக்கு மாற்றவா?",
    ],
    "rto": [
        "Return this order to the sender?",
        "ऑर्डर वापस भेज दें?",
        "Order wapas bhej dein?",
        "ஆர்டரைத் திருப்பி அனுப்பவா?",
    ],
    "confirm": [
        "Reply Yes to confirm or No to change.",
        "पुष्टि के लिए हाँ या बदलने के लिए नहीं लिखें।",
        "Confirm karne ke liye haan, badalne ke liye nahi likhein.",
        "உறுதிப்படுத்த ஆம், மாற்ற இல்லை என அனுப்பவும்.",
    ],
    "done_reattempt": [
        "Your new delivery attempt is booked.",
        "दोबारा डिलीवरी तय हो गई है।",
        "Nayi delivery book ho gayi hai.",
        "மீண்டும் டெலிவரி செய்ய பதிவு செய்யப்பட்டது.",
    ],
    "done_address_update": [
        "Your delivery address has been updated.",
        "आपका पता बदल दिया गया है।",
        "Aapka address update ho gaya hai.",
        "உங்கள் முகவரி புதுப்பிக்கப்பட்டது.",
    ],
    "done_prepaid": [
        "Dellivery sent a payment link. Payment is still pending.",
        "Dellivery ने भुगतान लिंक भेज दिया है। भुगतान बाकी है।",
        "Dellivery ne payment link bheja hai. Payment abhi baaki hai.",
        "Dellivery இணைப்பை அனுப்பியுள்ளது. பணம் இன்னும் செலுத்தப்படவில்லை.",
    ],
    "done_rto": [
        "Return to sender confirmed. Thank you.",
        "वापसी की पुष्टि हो गई है। धन्यवाद।",
        "Return confirm ho gaya. Dhanyavaad.",
        "திருப்பி அனுப்புவது உறுதி செய்யப்பட்டது. நன்றி.",
    ],
    "opt_out": [
        "You are opted out. No more messages.",
        "संदेश बंद कर दिए गए हैं।",
        "Messages band kar diye hain.",
        "இனி செய்திகள் வராது.",
    ],
    "close_politely": [
        "Sorry for the trouble. I'll close this chat. You can contact the delivery desk for help.",
        "असुविधा के लिए खेद है। चैट बंद कर रहे हैं। मदद के लिए डिलीवरी टीम से संपर्क करें।",
        "Takleef ke liye sorry. Chat band kar rahe hain. Help ke liye delivery team se contact karein.",
        "சிரமத்திற்கு வருந்துகிறோம். உரையாடலை முடிக்கிறோம். உதவிக்கு டெலிவரி குழுவைத் தொடர்பு கொள்ளவும்.",
    ],
    "no_promise": [
        "I can't offer a refund, discount or free delivery. Would you prefer another attempt or a return?",
        "रिफंड, छूट या मुफ्त डिलीवरी नहीं दे सकते। फिर भेजें या वापस करें?",
        "Refund, discount ya free delivery nahi de sakte. Dobara bhejein ya return karein?",
        "பணத்திருப்பம், தள்ளுபடி அல்லது இலவச டெலிவரி வழங்க முடியாது. மீண்டும் வரவா அல்லது திருப்பி அனுப்பவா?",
    ],
    "redirect": [
        "I can help with this delivery. Would you like a new slot, an address change, online payment or a return?",
        "मैं डिलीवरी में मदद कर सकता हूँ। नया समय, सही पता, ऑनलाइन भुगतान या वापसी?",
        "Delivery mein help kar sakte hain. Naya slot, address change, online payment ya return?",
        "டெலிவரிக்கு உதவ முடியும். வேறு நேரம், முகவரி மாற்றம், ஆன்லைன் கட்டணம் அல்லது திருப்பி அனுப்ப வேண்டுமா?",
    ],
    "human": [
        "I've handed this to the delivery desk for review.",
        "डिलीवरी टीम को जाँच के लिए भेजा है।",
        "Delivery team ko review ke liye bheja hai.",
        "டெலிவரி குழுவின் ஆய்வுக்கு அனுப்பப்பட்டுள்ளது.",
    ],
    "reminder": [
        "One reminder about your delivery. Do you still need help?",
        "डिलीवरी के बारे में एक अनुस्मारक। क्या अभी भी मदद चाहिए?",
        "Delivery ka ek reminder. Abhi bhi help chahiye?",
        "டெலிவரி குறித்த நினைவூட்டல். இன்னும் உதவி தேவையா?",
    ],
}


def say(s, key, **kw):
    return P[key][LANG.index(s["lang"])].format(**kw)
