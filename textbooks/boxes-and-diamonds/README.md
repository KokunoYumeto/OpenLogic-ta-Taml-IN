# பெட்டிகளும் வைரங்களும்

_பெட்டிகளும் வைரங்களும்_ என்பது, ரிச்சர்ட் சாக் எழுதிய
_[Boxes and Diamonds](https://bd.openlogicproject.org/)_ என்ற பாடநூலின் தமிழ்
மொழிபெயர்ப்பு: Open Logic Project ஐ அடிப்படையாகக் கொண்ட, வாய்ப்புநிலைத்
தருக்கங்களுக்கும் பிற கருத்துநிலைத் தருக்கங்களுக்குமான ஒரு பாடநூல். இயல்பான
வாய்ப்புநிலைத் தருக்கங்கள், தொடர்புசார் பொருண்மையியல், அடிகோள் நிறுவல்
முறைமைகள், அட்டவணை மர நிறுவல் முறைமைகள், உள்ளுணர்வுவாதத் தருக்கம்,
உண்மைக்கு மாறான நிபந்தனைகள் ஆகியவற்றை இது உள்ளடக்குகிறது.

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
- `locale/ta/textbooks/boxes-and-diamonds/` இல்
  `latexmk -r ../../latexmkrc bd-screen.tex` ஐ, அல்லது வெறுமனே `make` ஐ
  இயக்குங்கள்.

git கொண்டு:
```
git clone https://github.com/OpenLogicProject/OpenLogic.git
cd OpenLogic/assets
git clone https://github.com/OpenLogicProject/portraits.git
git clone https://github.com/OpenLogicProject/photos.git
cd ../locale
git clone https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN.git ta
cd ta/textbooks/boxes-and-diamonds
latexmk -r ../../latexmkrc bd-screen.tex
```

`bd-screen.tex` திரையில் வாசிப்பதற்கான வண்ணப் பதிப்பையும்
(`bd-screen-ta.pdf`), `bd-print.tex` அச்சிடுவதற்கான கறுப்பு-வெள்ளைப்
பதிப்பையும் (`bd-print-ta.pdf`) உருவாக்குகின்றன. இரண்டும் நூலின்
உள்ளடக்கத்தைக் கொண்ட `bd.tex` ஐ ஏற்றுகின்றன; அது
`locale/ta/content/` இலுள்ள மொழிபெயர்க்கப்பட்ட உரைகளைச் சேர்க்கிறது.

[![கிரியேட்டிவ் காமன்ஸ் உரிமம்](https://mirrors.creativecommons.org/presskit/buttons/88x31/png/by.png)](https://creativecommons.org/licenses/by/4.0/deed.ta)

[ரிச்சர்ட் சாக்](https://richardzach.org/) எழுதிய
_[Boxes and Diamonds](https://bd.openlogicproject.org/)_
[கிரியேட்டிவ் காமன்ஸ் பெயர்சுட்டுதல் 4.0 பன்னாட்டு
உரிமத்தின்](https://creativecommons.org/licenses/by/4.0/deed.ta) கீழ்
வழங்கப்படுகிறது; இம்மொழிபெயர்ப்பும் அவ்வாறே. அட்டையில் உள்ள உருவப்படங்கள் மேத்யூ லெட்பீட்டர் (Matthew Leadbeater)
வரைந்தவை, CC BY-NC 4.0 உரிமத்தின் கீழ் உள்ளவை.

---
title: 'பெட்டிகளும் வைரங்களும்: வாய்ப்புநிலைத் தருக்கத்துக்கு ஒரு திறந்த அறிமுகம்'
lang: ta
author:
- Richard Zach
- Open Logic Project
description: |
  ரிச்சர்ட் சாக்கின் திறந்த பாடநூலான Boxes and Diamonds இன், செயற்கை நுண்ணறிவால் செய்யப்பட்ட தமிழ் மொழிபெயர்ப்பு: வாய்ப்புநிலைத் தருக்கமும் பிற கருத்துநிலைத் தருக்கங்களும்
---
