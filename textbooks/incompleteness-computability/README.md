# முழுமையின்மையும் கணிப்புத்தன்மையும்

_முழுமையின்மையும் கணிப்புத்தன்மையும்_ என்பது, ரிச்சர்ட் சாக் எழுதிய
_[Incompleteness and Computability](https://ic.openlogicproject.org/)_ என்ற
பாடநூலின் தமிழ் மொழிபெயர்ப்பு. கோடலின் முழுமையின்மைத் தேற்றங்கள்,
கணிப்புத்தன்மைக் கோட்பாடு பற்றிய இந்நூல், கால்கரி பல்கலைக்கழகத்தின் Logic III
பாடநெறிக்காக, Open Logic Project ஐ அடிப்படையாகக் கொண்டு உருவாக்கப்பட்டது.
மீள்வரையறைச் சார்புக் கோட்பாடு, தொடரமைப்பின் எண்கணிதமாக்கம், முதல், இரண்டாம்
முழுமையின்மைத் தேற்றங்கள், எண்கணிதத்தின் மாதிரிகள், இரண்டாம்தரத் தருக்கம்,
லாம்டா கலனம் ஆகியவற்றை இது உள்ளடக்குகிறது.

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
- `locale/ta/textbooks/incompleteness-computability/` இல்
  `latexmk -r ../../latexmkrc ic-screen.tex` ஐ, அல்லது வெறுமனே `make` ஐ
  இயக்குங்கள்.

git கொண்டு:
```
git clone https://github.com/OpenLogicProject/OpenLogic.git
cd OpenLogic/assets
git clone https://github.com/OpenLogicProject/portraits.git
git clone https://github.com/OpenLogicProject/photos.git
cd ../locale
git clone https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN.git ta
cd ta/textbooks/incompleteness-computability
latexmk -r ../../latexmkrc ic-screen.tex
```

`ic-screen.tex` திரையில் வாசிப்பதற்கான வண்ணப் பதிப்பையும்
(`ic-screen-ta.pdf`), `ic-print.tex` அச்சிடுவதற்கான கறுப்பு-வெள்ளைப்
பதிப்பையும் (`ic-print-ta.pdf`) உருவாக்குகின்றன. இரண்டும் நூலின்
உள்ளடக்கத்தைக் கொண்ட `ic.tex` ஐ ஏற்றுகின்றன; அது
`locale/ta/content/` இலுள்ள மொழிபெயர்க்கப்பட்ட உரைகளைச் சேர்க்கிறது.

[![கிரியேட்டிவ் காமன்ஸ் உரிமம்](https://mirrors.creativecommons.org/presskit/buttons/88x31/png/by.png)](https://creativecommons.org/licenses/by/4.0/deed.ta)

[ரிச்சர்ட் சாக்](https://richardzach.org/) எழுதிய
_[Incompleteness and Computability](https://ic.openlogicproject.org/)_
[கிரியேட்டிவ் காமன்ஸ் பெயர்சுட்டுதல் 4.0 பன்னாட்டு
உரிமத்தின்](https://creativecommons.org/licenses/by/4.0/deed.ta) கீழ்
வழங்கப்படுகிறது; இம்மொழிபெயர்ப்பும் அவ்வாறே. அட்டையிலும் விளக்கப்படங்களிலும் உள்ள உருவப்படங்கள் மேத்யூ லெட்பீட்டர் (Matthew
Leadbeater) வரைந்தவை, CC BY-NC 4.0 உரிமத்தின் கீழ் உள்ளவை;
நிழற்படங்களுக்குத் தனி விதிமுறைகள் உள்ளன; அவை நிழற்படங்களுக்கான
நன்றியுரையில் தரப்பட்டுள்ளன.

---
title: 'முழுமையின்மையும் கணிப்புத்தன்மையும்: கோடலின் முழுமையின்மைத் தேற்றங்களுக்கு ஒரு திறந்த அறிமுகம்'
lang: ta
author:
- Richard Zach
- Open Logic Project
description: |
  ரிச்சர்ட் சாக்கின் திறந்த பாடநூலான Incompleteness and Computability இன், செயற்கை நுண்ணறிவால் செய்யப்பட்ட தமிழ் மொழிபெயர்ப்பு: மீள்வரையறைச் சார்புக் கோட்பாடு, கோடலின் முழுமையின்மைத் தேற்றம், எண்கணிதத்தின் மாதிரிகள், இரண்டாம்தரத் தருக்கம், லாம்டா கலனம்
---
