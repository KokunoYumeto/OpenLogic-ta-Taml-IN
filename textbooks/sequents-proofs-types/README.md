# தொடரணிகள், நிறுவல்கள், வகைகள்

_தொடரணிகள், நிறுவல்கள், வகைகள்_ என்பது,
_[Sequents, Proofs, Types](https://builds.openlogicproject.org/textbooks/sequents-proofs-types/)_
என்ற பாடநூலின் தமிழ் மொழிபெயர்ப்பு: Open Logic Project ஐ அடிப்படையாகக்
கொண்ட, நிறுவல் கோட்பாடு பற்றிய ஒரு பாடநூல். இது இன்னும் பெருமளவில்
உருவாக்கத்தில் உள்ள ஒரு பணி!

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
- `locale/ta/textbooks/sequents-proofs-types/` இல்
  `latexmk -r ../../latexmkrc spt-screen.tex` ஐ, அல்லது வெறுமனே `make` ஐ
  இயக்குங்கள்.

git கொண்டு:
```
git clone https://github.com/OpenLogicProject/OpenLogic.git
cd OpenLogic/assets
git clone https://github.com/OpenLogicProject/portraits.git
git clone https://github.com/OpenLogicProject/photos.git
cd ../locale
git clone https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN.git ta
cd ta/textbooks/sequents-proofs-types
latexmk -r ../../latexmkrc spt-screen.tex
```

`spt-screen.tex` திரையில் வாசிப்பதற்கான வண்ணப் பதிப்பையும்
(`spt-screen-ta.pdf`), `spt-print.tex` அச்சிடுவதற்கான கறுப்பு-வெள்ளைப்
பதிப்பையும் (`spt-print-ta.pdf`) உருவாக்குகின்றன. இரண்டும் நூலின்
உள்ளடக்கத்தைக் கொண்ட `spt.tex` ஐ ஏற்றுகின்றன; அது
`locale/ta/content/` இலுள்ள மொழிபெயர்க்கப்பட்ட உரைகளைச் சேர்க்கிறது.

[![கிரியேட்டிவ் காமன்ஸ் உரிமம்](https://mirrors.creativecommons.org/presskit/buttons/88x31/png/by.png)](https://creativecommons.org/licenses/by/4.0/deed.ta)

[ரிச்சர்ட் சாக்](https://richardzach.org/) எழுதிய
_[Sequents, Proofs, Types](https://builds.openlogicproject.org/textbooks/sequents-proofs-types/)_
[கிரியேட்டிவ் காமன்ஸ் பெயர்சுட்டுதல் 4.0 பன்னாட்டு
உரிமத்தின்](https://creativecommons.org/licenses/by/4.0/deed.ta) கீழ்
வழங்கப்படுகிறது; இம்மொழிபெயர்ப்பும் அவ்வாறே. அட்டையில் உள்ள உருவப்படங்கள் மேத்யூ லெட்பீட்டர் (Matthew Leadbeater)
வரைந்தவை, CC BY-NC 4.0 உரிமத்தின் கீழ் உள்ளவை.

---
title: 'தொடரணிகள், நிறுவல்கள், வகைகள்: நிறுவல் கோட்பாட்டுக்கு ஒரு திறந்த அறிமுகம்'
lang: ta
author:
- Open Logic Project
description: |
  Open Logic Project ஐ அடிப்படையாகக் கொண்ட, நிறுவல் கோட்பாடு பற்றிய பாடநூலான Sequents, Proofs, Types இன், செயற்கை நுண்ணறிவால் செய்யப்பட்ட தமிழ் மொழிபெயர்ப்பு
---
