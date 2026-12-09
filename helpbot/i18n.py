from __future__ import annotations

import re

URDU = re.compile(r"[؀-ۿ]")

STRINGS = {
    "greeting": {"en": "Hi! I'm the Corporate Portal helper. Tell me what's going on with a payment, a batch, a file or your access, in your own words, and we'll sort it out together.", "ur": 'السلام علیکم! میں کارپوریٹ پورٹل کا مددگار ہوں۔ ادائیگی، بیچ، فائل یا رسائی کا جو بھی مسئلہ ہے اپنے الفاظ میں بتائیں، ہم مل کر حل کرتے ہیں۔', "rur": 'Assalam o alaikum! Main Corporate Portal ka helper hoon. Payment, batch, file ya access ka jo bhi masla hai apne alfaaz mein batayein, hum milkar hal karte hain.'},
    "pin_warning": {"en": "Please don't share PINs, OTPs, passwords or tokens in this chat. I removed it from your message, and no one from us will ever ask for it.",
                    "ur": "براہ کرم پن، او ٹی پی، پاس ورڈ یا ٹوکن اس چیٹ میں شیئر نہ کریں۔ میں نے اسے پیغام سے ہٹا دیا ہے۔ ہماری طرف سے کوئی یہ نہیں مانگے گا۔", "rur": "Meherbani karke is chat mein PIN, OTP, password ya token share na karein. Maine isay aap ke message se hata diya hai. Hamari taraf se koi yeh nahi maangega."},
    "case_created": {"en": "I've raised case {ref} with {team}. Expected first response: within {sla}. A person will follow up; I can't promise the outcome.",
                     "ur": "میں نے {team} کے لیے کیس {ref} بنا دیا ہے۔ پہلا جواب متوقع: {sla} کے اندر۔ ایک فرد آپ سے رابطہ کرے گا؛ میں نتیجے کی ضمانت نہیں دے سکتا۔", "rur": "Maine {team} ke liye case {ref} bana diya hai. Pehla jawab {sla} ke andar mutawaqqe hai. Koi shakhs aap se rabta karega; main natije ki zamanat nahi de sakta."},
    "fraud": {"en": "This sounds urgent and possibly a security issue. I've raised it at the highest priority and alerted {team} and their manager now. If you can, also call {hotline}. Please don't approve or retry anything else in the portal until they contact you.",
              "ur": "یہ فوری اور ممکنہ سکیورٹی مسئلہ لگتا ہے۔ میں نے اسے سب سے اعلیٰ ترجیح پر درج کر کے {team} اور ان کے مینیجر کو ابھی مطلع کر دیا ہے۔ ممکن ہو تو {hotline} پر بھی کال کریں۔ رابطے تک پورٹل میں مزید کچھ منظور یا دوبارہ نہ کریں۔", "rur": "Yeh fori aur mumkin hai security ka masla ho. Maine isay sab se ooncha priority par {team} aur unke manager ko abhi bata diya hai. Mumkin ho to {hotline} par bhi call karein. Rabta hone tak portal mein kuch aur approve ya dobara na karein."},
    "wrong_payment": {"en": "I'm sorry, this is time-critical. I've raised it at the highest priority and alerted {team} now so they can contact the receiving provider. Recovery depends on that provider and I can't promise it. Call {hotline} if you can.",
                      "ur": "معذرت، یہ وقت کے لحاظ سے اہم ہے۔ میں نے اعلیٰ ترین ترجیح پر درج کر کے {team} کو ابھی مطلع کر دیا ہے تاکہ وہ وصول کنندہ فراہم کنندہ سے رابطہ کریں۔ واپسی اس فراہم کنندہ پر منحصر ہے، ضمانت نہیں۔ ممکن ہو تو {hotline} پر کال کریں۔", "rur": "Maazrat, yeh waqt ke lihaz se aham hai. Maine sab se ooncha priority par {team} ko abhi bata diya hai taake woh receiving provider se rabta karein. Wapsi us provider par munhasir hai, zamanat nahi. Mumkin ho to {hotline} par call karein."},
    "compromised": {"en": "Treat this as a security incident. I've alerted {team} immediately. Ask your company admin to disable the affected user and do not use that token again. Call {hotline} if you can.",
                    "ur": "اسے سکیورٹی واقعہ سمجھیں۔ میں نے {team} کو فوراً مطلع کر دیا ہے۔ اپنے کمپنی ایڈمن سے متاثرہ صارف بند کروائیں اور وہ ٹوکن دوبارہ استعمال نہ کریں۔ ممکن ہو تو {hotline} پر کال کریں۔", "rur": "Ise security incident samjhein. Maine {team} ko foran bata diya hai. Apne company admin se mutasir user band karwayein aur woh token dobara istemal na karein. Mumkin ho to {hotline} par call karein."},
    "breach": {"en": "This is being treated as a possible data breach. I've alerted {team} immediately.", "ur": "اسے ممکنہ ڈیٹا لیک سمجھا جا رہا ہے۔ میں نے {team} کو فوراً مطلع کر دیا ہے۔", "rur": "Ise mumkina data breach samjha ja raha hai. Maine {team} ko foran bata diya hai."},
    "deadline": {"en": "Understood, payroll timing is at risk. I've raised this as high priority with {team}.", "ur": "سمجھ گیا، تنخواہ کا وقت خطرے میں ہے۔ میں نے {team} کے پاس اسے اعلیٰ ترجیح پر درج کر دیا ہے۔", "rur": "Samajh gaya, tankhwah ka waqt khatre mein hai. Maine {team} ke paas ise high priority par darj kar diya hai."},
    "regulatory": {"en": "This needs our compliance team. I've passed it to {team} with high priority.", "ur": "اس کے لیے ہماری کمپلائنس ٹیم درکار ہے۔ میں نے {team} کو اعلیٰ ترجیح پر بھیج دیا ہے۔", "rur": "Is ke liye hamari compliance team chahiye. Maine {team} ko high priority par bhej diya hai."},
    "outage": {"en": "That sounds like a platform issue. I've raised it with {team} at high priority.", "ur": "یہ پلیٹ فارم کا مسئلہ لگتا ہے۔ میں نے {team} کو اعلیٰ ترجیح پر بتا دیا ہے۔", "rur": "Yeh platform ka masla lagta hai. Maine {team} ko high priority par bata diya hai."},
    "handoff_offer": {"en": "I'm sorry, this isn't getting you there. I can pass it to a person with everything you've told me, so you won't have to repeat yourself. Just say yes and I'll do it.", "ur": 'معذرت، مسئلہ حل نہیں ہو رہا۔ آپ کی ہر بات کے ساتھ میں کسی فرد کو دے سکتا ہوں، دوبارہ بتانا نہیں پڑے گا۔ بس جی کہیں۔', "rur": 'Maazrat, masla hal nahi ho raha. Main aap ki batayi har baat ke saath kisi shakhs ko de sakta hoon, aap ko dobara batana nahi parega. Bas haan kahein.'},
    "no_answer": {"en": "I don't have anything reliable on that, and I'd rather not guess. I can pass it to the right team so they come back to you. Want me to do that?", "ur": 'میرے پاس اس پر کوئی مستند معلومات نہیں، اور میں اندازہ نہیں لگانا چاہتا۔ میں درست ٹیم کو دے سکتا ہوں تاکہ وہ آپ سے رابطہ کریں۔ کیا کر دوں؟', "rur": 'Mere paas is par koi pukhta maloomat nahi, aur main andaza nahi lagana chahta. Main sahi team ko de sakta hoon taake woh aap se rabta karein. Kya main kar dun?'},
    "out_of_scope": {"en": "That's a bit outside what I can help with. I'm here for Corporate Portal payments, batches, files, fees and access. Is there anything like that I can look at for you?", "ur": 'یہ میری مدد کے دائرے سے باہر ہے۔ میں کارپوریٹ پورٹل کی ادائیگیوں، بیچز، فائلز، فیس اور رسائی میں مدد کرتا ہوں۔ کیا ان میں سے کچھ ہے جو میں دیکھوں؟', "rur": 'Yeh meri madad se thora bahar hai. Main Corporate Portal ki payments, batches, files, fees aur access mein madad karta hoon. Kya inmein se kuch hai jo main dekh sakun?'},
    "no_live": {"en": "I can't see live data for that batch here.", "ur": "میں یہاں اس بیچ کا لائیو ڈیٹا نہیں دیکھ سکتا۔", "rur": "Main yahan us batch ka live data nahi dekh sakta."},
    "limit_reached": {"en": "This chat has reached its message limit. Please start a new chat or ask for a person.", "ur": "اس چیٹ کی پیغام حد پوری ہو گئی ہے۔ نئی چیٹ شروع کریں یا کسی فرد سے رابطہ مانگیں۔", "rur": "Is chat ki message hadd poori ho gayi hai. Nayi chat shuru karein ya kisi shakhs se rabta maangein."},
    "too_fast": {"en": "You're sending messages very quickly. Please wait a few seconds.", "ur": "آپ بہت تیزی سے پیغام بھیج رہے ہیں۔ چند سیکنڈ انتظار کریں۔", "rur": "Aap bohat tezi se message bhej rahe hain. Chand second intezar karein."},
    "refuse_action": {"en": "I can't approve, retry, reverse, release, freeze or recall payments from this chat, that has to be done by the team. I can raise a case so they look at it. Want me to?", "ur": 'میں اس چیٹ سے ادائیگیاں منظور، دوبارہ، ریورس، جاری، فریز یا ریکال نہیں کر سکتا، یہ ٹیم کا کام ہے۔ میں کیس بنا سکتا ہوں تاکہ وہ دیکھیں۔ کیا بنا دوں؟', "rur": 'Main is chat se payments approve, retry, reverse, release, freeze ya recall nahi kar sakta, yeh team ka kaam hai. Main case bana sakta hoon taake woh dekhein. Kya bana dun?'},
    "sorry": {"en": "Sorry that didn't do it. What do you see now? A rough description is enough, no code needed. Or if you'd rather, I can pass this to a person.", "ur": 'معذرت، اس سے مسئلہ حل نہیں ہوا۔ اب کیا نظر آ رہا ہے؟ موٹا موٹا بتانا کافی ہے، کوڈ ضروری نہیں۔ یا چاہیں تو میں کسی فرد کو دے دوں۔', "rur": 'Maazrat, isse masla hal nahi hua. Ab kya nazar aa raha hai? Mota mota batana kaafi hai, code ki zaroorat nahi. Ya chahein to main kisi shakhs ko de dun.'},
    "glad": {"en": "Great, glad that's sorted. If anything else comes up, just tell me.", "ur": 'بہت خوب، خوشی ہوئی کہ مسئلہ حل ہو گیا۔ کچھ اور ہو تو بتا دیں۔', "rur": 'Bohat khoob, khushi hui ke masla hal ho gaya. Kuch aur ho to bata dein.'},
    "vague": {"en": "Happy to help. What is going wrong? For example: payments not reaching employees, a file that won't upload, an approval that's stuck, a login problem, or a fee question. You can describe it in your own words, no error code needed.",
              "ur": "میں مدد کے لیے حاضر ہوں۔ مسئلہ کیا ہے؟ مثلاً ادائیگی نہیں پہنچی، فائل اپ لوڈ نہیں ہو رہی، منظوری رکی ہوئی ہے، لاگ ان یا فیس کا سوال۔ اپنے الفاظ میں بتائیں، ایرر کوڈ ضروری نہیں۔", "rur": "Madad ke liye hazir hoon. Masla kya hai? Misal: payment nahi pohanchi, file upload nahi ho rahi, approval ruki hui hai, login ya fee ka sawal. Apne alfaaz mein batayein, error code zaroori nahi."},
    "ask_batch": {"en": "If you have the batch ID (e.g. BATCH-1001) I can also check its status. It's optional.", "ur": "اگر بیچ آئی ڈی ہو تو میں اسٹیٹس بھی دیکھ سکتا ہوں (لازمی نہیں)۔", "rur": "Agar batch ID ho (misal BATCH-1001) to main status bhi dekh sakta hoon. Zaroori nahi."},
    "which": {"en": "I want to point you to the right fix. Is it more like {options}? Or tell me a bit more about what you're seeing.", "ur": 'میں درست حل بتانا چاہتا ہوں۔ کیا یہ {options} جیسا ہے؟ یا مزید بتائیں کہ آپ کیا دیکھ رہے ہیں۔', "rur": 'Main sahi hal batana chahta hoon. Kya yeh {options} jaisa hai? Ya thora aur batayein ke aap kya dekh rahe hain.'},
    "none_hand": {"en": "Understood. I'll hand this to a person with everything you've told me. Shall I raise a case?", "ur": "سمجھ گیا۔ آپ کی ہر بات کے ساتھ کسی فرد کو دے دوں گا۔ کیا کیس بنا دوں؟", "rur": "Samajh gaya. Aap ki har baat ke saath kisi shakhs ko de dunga. Kya case bana dun?"},
    "ask_detail": {"en": "What is going wrong with it? Describe what you see in your own words.", "ur": "اس میں کیا مسئلہ ہے؟ اپنے الفاظ میں بتائیں۔", "rur": "Is mein kya masla hai? Apne alfaaz mein batayein."},
    "live": {"en": "Live status for {b} (demo data): {status}, {failed} failed row(s), updated {at}.", "ur": "{b} کی حالت: {status}، ناکام قطاریں {failed}، تازہ کاری {at}۔", "rur": "{b} ki halat (demo data): {status}, nakaam qatarein {failed}, update {at}."},
    "live_missing": {"en": "I can't find {b} under your account.", "ur": "آپ کے اکاؤنٹ میں {b} نہیں ملا۔", "rur": "Aap ke account mein {b} nahi mila."},
    "retrying": {"en": "(Our alert to the team is being retried; your case is saved.)", "ur": "(ٹیم کو الرٹ دوبارہ بھیجا جا رہا ہے؛ آپ کا کیس محفوظ ہے۔)", "rur": "(Team ko alert dobara bheja ja raha hai; aap ka case mehfooz hai.)"},
    "lead_in": {"en": "Thanks, that helps. Here's what I'd check:|Okay, let's look at this together.|Got it. Here's what I'd try:", "ur": 'شکریہ، یہ مددگار ہے۔ میں یہ دیکھوں گا:|ٹھیک ہے، مل کر دیکھتے ہیں۔|سمجھ گیا۔ یہ آزمائیں:', "rur": 'Shukriya, yeh madadgar hai. Main yeh dekhunga:|Theek hai, milkar dekhte hain.|Samajh gaya. Yeh try karein:'},
    "check_in": {"en": "Does that sort it out? If not, tell me what you see now and I'll look again.|Let me know how that goes. If it still isn't right, tell me what changed.|Try that and tell me what happens. I'm here if it doesn't work.", "ur": 'کیا اس سے مسئلہ حل ہوا؟ اگر نہیں تو اب جو نظر آ رہا ہے بتائیں، میں دوبارہ دیکھتا ہوں۔|آزما کر بتائیں کیا ہوا۔ پھر بھی ٹھیک نہ ہو تو بتائیں کیا بدلا۔|یہ آزمائیں اور بتائیں کیا ہوا۔ کام نہ کرے تو میں یہیں ہوں۔', "rur": 'Kya isse masla hal hua? Agar nahi, to ab jo nazar aa raha hai batayein, main dobara dekhta hoon.|Try karke bata dein kya hua. Agar phir bhi theek na ho to batayein kya badla.|Yeh try karein aur batayein kya hua. Agar kaam na kare to main yahin hoon.'},
    "empathy": {"en": "I'm sorry you're dealing with this.|That sounds frustrating, let's get it sorted.|Sorry about the trouble.", "ur": 'افسوس کہ آپ کو یہ مسئلہ درپیش ہے۔|یہ پریشان کن ہے، آئیں حل کرتے ہیں۔|تکلیف کے لیے معذرت۔', "rur": 'Afsos ke aap ko yeh masla pesh aa raha hai.|Yeh pareshan kun hai, chalein hal karte hain.|Takleef ke liye maazrat.'},
    "still_vague": {"en": "Sorry, I want to be sure I understand. What happens when you try, and who or what does it affect? A message on screen, the batch status or the number of people affected all help.", "ur": "معذرت، میں ٹھیک سے سمجھنا چاہتا ہوں۔ کوشش کرنے پر کیا ہوتا ہے اور اس سے کون یا کیا متاثر ہو رہا ہے؟ اسکرین کا پیغام، بیچ کی حالت یا متاثرہ لوگوں کی تعداد مددگار ہو گی۔", "rur": "Maazrat, main theek se samajhna chahta hoon. Koshish karne par kya hota hai aur is se kaun ya kya mutasir ho raha hai? Screen ka message, batch ki halat ya mutasir logon ki tadaad madadgar hogi."},
    "status_only": {"en": "That fits what I described above, so the same steps still apply. Tell me what you see after trying them, or I can pass this to a person.", "ur": "یہ اوپر بتائی گئی صورتحال سے ملتا ہے، اس لیے وہی اقدامات لاگو ہیں۔ آزمانے کے بعد جو نظر آئے بتائیں، یا میں کسی فرد کو دے دوں۔", "rur": "Yeh upar bataye gaye masle se milta hai, is liye wohi steps lagoo hain. Try karne ke baad jo nazar aaye batayein, ya main kisi shakhs ko de dun."},
    "chips_yes_no": {"en": "Yes, raise a case|Not now", "ur": "جی، کیس بنائیں|ابھی نہیں", "rur": "Haan, case banayein|Abhi nahi"},
    "chips_feedback": {"en": "That solved it|Didn't help|Talk to a person", "ur": "حل ہو گیا|حل نہیں ہوا|کسی فرد سے بات", "rur": "Hal ho gaya|Hal nahi hua|Kisi shakhs se baat"},
    "chips_start": {"en": "Failed disbursement|File upload error|Payment went to wrong person|Report suspected fraud|Talk to a person",
                    "ur": "ادائیگی ناکام|فائل اپ لوڈ کی غلطی|غلط شخص کو ادائیگی|مشکوک دھوکہ رپورٹ کریں|کسی فرد سے بات", "rur": "Payment fail|File upload error|Ghalat banday ko payment|Fraud report karein|Kisi shakhs se baat"},
    "none_of_these": {"en": "None of these", "ur": "ان میں سے کوئی نہیں", "rur": "Inmein se koi nahi"},
    "urgent": {"en": "This sounds urgent ({sev}), and I'm sorry you're dealing with it. I haven't contacted anyone yet. If you can, please call {hotline} now and hold off approving or retrying anything in the portal. If you say yes, I'll raise it right away at the highest priority with {team}.", "ur": 'یہ فوری لگتا ہے ({sev})، اور معذرت کہ آپ اس کا سامنا کر رہے ہیں۔ میں نے ابھی کسی سے رابطہ نہیں کیا۔ ممکن ہو تو ابھی {hotline} پر کال کریں اور پورٹل میں مزید کچھ منظور یا دوبارہ نہ کریں۔ جی کہیں تو میں {team} کے پاس فوراً اعلیٰ ترین ترجیح پر کیس بنا دوں گا۔', "rur": 'Yeh fori lagta hai ({sev}), aur afsos ke aap is se guzar rahe hain. Maine abhi kisi se rabta nahi kiya. Mumkin ho to abhi {hotline} par call karein aur portal mein mazeed kuch approve ya retry na karein. Haan kahein to main {team} ke paas foran sab se oonchi priority par case bana dunga.'},
    "chips_urgent": {"en": "Yes, raise it now|Not now", "ur": "جی، ابھی بنائیں|ابھی نہیں", "rur": "Haan, abhi banayein|Abhi nahi"},
    "copy_sent": {"en": "A copy of the ticket has been emailed to you.", "ur": "ٹکٹ کی نقل آپ کو ای میل کر دی گئی ہے۔", "rur": "Ticket ki copy aap ko email kar di gayi hai."},
    "too_long": {"en": "That message is too long. Please shorten it.", "ur": "پیغام بہت لمبا ہے۔ مختصر کریں۔", "rur": "Message bohat lamba hai. Mukhtasar karein."},
}


# everyday Roman Urdu function words that are not English words: two of them in one message mean the client is writing Roman Urdu
ROMAN = set("hai hain nahi nahin nhi hua hui gaya gayi gaye ka ki ke ko mein kya kyun mera meri mere hamari hamara hum aap raha rahi rahe kar karo karen kro tha thi abhi bhi aur par wala wali kaise kahan chahiye masla mushkil assalam alaikum walaikum salam diya diye kiya kiye liya galti ja jaa lag bata bhool khul".split())


ENGLISH = set("the is are my please and what how can i we our you to with this that have not".split())


def detect_language(text: str, current: str = "en") -> str:
    """ur = Urdu script, rur = Roman Urdu, en = English. Sticky: a language stays until the client clearly switches."""
    letters = [c for c in text if c.isalpha()]
    if letters and sum(1 for c in letters if URDU.match(c)) / len(letters) > 0.3:
        return "ur"
    marks = sum(w in ROMAN for w in re.findall(r"[a-z]+", text.lower()))
    if marks >= 2 or (marks and current == "rur"):
        return "rur"
    english = sum(w in ENGLISH for w in re.findall(r"[a-z]+", text.lower()))
    return "en" if english >= 2 or current == "en" else current        # leave Roman Urdu or Urdu only when the client clearly writes English


def t(key: str, lang: str, **kw) -> str:
    s = STRINGS[key].get(lang) or STRINGS[key]["en"]      # Roman Urdu falls back to English for texts without a Roman version
    return s.format(**kw) if kw else s


def chips(key: str, lang: str) -> list[str]:
    return t(key, lang).split("|")


def pick(key: str, lang: str, n: int) -> str:
    """One of several phrasings, rotated by n so the bot does not repeat itself word for word."""
    v = t(key, lang).split("|")
    return v[n % len(v)]


def prose(names: list[str], lang: str) -> str:
    """'“A”, “B” or “C”' in the client's language."""
    q = [f"“{x}”" for x in names]
    word = {"en": " or ", "rur": " ya ", "ur": " یا "}.get(lang, " or ")
    return q[0] if len(q) == 1 else ", ".join(q[:-1]) + word + q[-1]
