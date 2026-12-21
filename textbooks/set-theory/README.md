# கணக் கோட்பாடு: ஒரு திறந்த அறிமுகம்

_கணக் கோட்பாடு: ஒரு திறந்த அறிமுகம்_ என்பது, டிம் பட்டன் எழுதிய
_[Set Theory: An Open Introduction](https://st.openlogicproject.org/)_ இன்
தமிழ் மொழிபெயர்ப்பு; கணக் கோட்பாட்டின் மெய்யியலுக்கான ஒரு சுருக்கமான
அறிமுகம். தருக்கத்தில் சிறிது பின்னணியும் உயர்நிலைப் பள்ளிக் கணிதத்தில்
சிறிதும் கொண்ட மாணவர்களுக்காக இது எழுதப்பட்டுள்ளது. இந்நூலின் இறுதியில்,
இதை வாசிக்கும் மாணவர்களுக்குப் பின்வருவன பற்றி ஓரளவு புரிதல்
ஏற்பட்டிருக்கலாம்:

- கணக் கோட்பாடு ஏன் தோன்றியது;
- கணிதத்தின் பெரும் பகுதிகளைக் கணக் கோட்பாடு + எண்கணிதத்துக்கு எவ்வாறு
  குறைப்பது;
- எண்கணிதத்தைக் கணக் கோட்பாட்டுக்குள் எவ்வாறு பதிப்பது;
- கணம் பற்றிய திரள்-படிநிலைமுறைக் கருத்தாக்கம் என்பது என்ன;
- ZFC இன் அடிகோள்களை நியாயப்படுத்த ஒருவர் எவ்வாறு முயலலாம்.

இந்நூலின் பாடப்பொருளில் பெரும்பகுதி டிம் பட்டனின் _Open Set Theory_
இலிருந்து வருகிறது.

இம்மொழிபெயர்ப்பைச் செயற்கை நுண்ணறிவு செய்தது; எந்த மனிதரும் அதைச்
சரிபார்க்கவில்லை. இந்நூலுக்கே உரிய உரைகளை Claude Opus 5.5 (Anthropic) மிக உயர் முயற்சி நிலையில் (effort xhigh)
மொழிபெயர்த்தது. அத்தியாயங்கள் [Open Logic Project இன் தமிழ்
மொழிபெயர்ப்பில்](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN) (KokunoYumeto தொகுப்பு)
உள்ளவையே; அவற்றை மொழிபெயர்த்த மாதிரிகள் அதன் README கோப்பில்
குறிப்பிடப்பட்டுள்ளன.

இந்த அடைவில் இந்நூலுக்கே உரிய LaTeX கோப்புகளும் விளக்கப்படங்களும்
மட்டுமே உள்ளன. மீதிப் பாடப்பொருள்
_[Open Logic Text](https://github.com/OpenLogicProject/OpenLogic/)_ இலும்
அதன் தமிழ் மொழிபெயர்ப்பிலும் உள்ளது.

இதைத் தொகுக்க:

- [நிழற்படங்கள்](https://github.com/OpenLogicProject/photos) `assets/photos`
  இலும் [உருவப்படங்கள்](https://github.com/OpenLogicProject/portraits)
  `assets/portraits` இலும் இருக்கும்படி, _Open Logic Text_ ஐ
  [GitHub](https://github.com/OpenLogicProject/OpenLogic/) இலிருந்து
  பதிவிறக்குங்கள்.
- அந்தப் படியின் `locale/ta` ஆகத் தமிழ் மொழிபெயர்ப்பைக் குளோன்
  செய்யுங்கள்.
- `locale/ta/textbooks/set-theory/` இல்
  `latexmk -r ../../latexmkrc settheory-screen.tex` ஐ, அல்லது வெறுமனே `make` ஐ
  இயக்குங்கள்.

git கொண்டு:
```
git clone https://github.com/OpenLogicProject/OpenLogic.git
cd OpenLogic/assets
git clone https://github.com/OpenLogicProject/portraits.git
git clone https://github.com/OpenLogicProject/photos.git
cd ../locale
git clone https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN.git ta
cd ta/textbooks/set-theory
latexmk -r ../../latexmkrc settheory-screen.tex
```

`settheory-screen.tex` திரையில் வாசிப்பதற்கான வண்ணப் பதிப்பையும்
(`settheory-screen-ta.pdf`), `settheory-print.tex` அச்சிடுவதற்கான கறுப்பு-வெள்ளைப்
பதிப்பையும் (`settheory-print-ta.pdf`) உருவாக்குகின்றன. இரண்டும் நூலின்
உள்ளடக்கத்தைக் கொண்ட `settheory.tex` ஐ ஏற்றுகின்றன; அது
`locale/ta/content/` இலுள்ள மொழிபெயர்க்கப்பட்ட உரைகளைச் சேர்க்கிறது.

[![கிரியேட்டிவ் காமன்ஸ் உரிமம்](https://mirrors.creativecommons.org/presskit/buttons/88x31/png/by.png)](https://creativecommons.org/licenses/by/4.0/deed.ta)

[டிம் பட்டன்](http://nottub.com/) எழுதிய
_[Set Theory](https://st.openlogicproject.org/)_
[கிரியேட்டிவ் காமன்ஸ் பெயர்சுட்டுதல் 4.0 பன்னாட்டு
உரிமத்தின்](https://creativecommons.org/licenses/by/4.0/deed.ta) கீழ்
வழங்கப்படுகிறது; இம்மொழிபெயர்ப்பும் அவ்வாறே. அட்டையிலும் விளக்கப்படங்களிலும் உள்ள உருவப்படங்கள் மேத்யூ லெட்பீட்டர் (Matthew
Leadbeater) வரைந்தவை, CC BY-NC 4.0 உரிமத்தின் கீழ் உள்ளவை;
நிழற்படங்களுக்குத் தனி விதிமுறைகள் உள்ளன; அவை நிழற்படங்களுக்கான
நன்றியுரையில் தரப்பட்டுள்ளன.

---
title: 'கணக் கோட்பாடு: ஒரு திறந்த அறிமுகம்'
lang: ta
author:
- Tim Button
- Open Logic Project
description: |
  டிம் பட்டனின் திறந்த பாடநூலான Set Theory இன், செயற்கை நுண்ணறிவால் செய்யப்பட்ட தமிழ் மொழிபெயர்ப்பு: கணக் கோட்பாடும் அதன் மெய்யியலும்
---
