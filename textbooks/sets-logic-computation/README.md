# கணங்கள், தருக்கம், கணக்கீடு

[![கணங்கள், தருக்கம், கணக்கீடு](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN/releases/latest/download/slc-ta.png)](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN/releases/latest/download/slc-screen-ta.pdf)

_கணங்கள், தருக்கம், கணக்கீடு_ என்பது, ரிச்சர்ட் சாக் எழுதிய மேல்தருக்கவியல்
அறிமுகப் பாடநூலான _[Sets, Logic, Computation](https://slc.openlogicproject.org/)_
இன் தமிழ் மொழிபெயர்ப்பு. முறைசாராத கணக்கோட்பாடு, முதல்தர தருக்கம்,
தொடரணிக் கணியம், இயல்பான வருவித்தல், நிறைவு தேற்றம், இறுதிக்குட்பட்ட
தன்மைத் தேற்றம், லோவென்ஹைம்–ஸ்கோலம் தேற்றம், டியூரிங் பொறிகள், நிற்றல்
சிக்கலின் தீர்மானிக்கவியலாமை, முதல்தர தருக்கத்தின் தீர்மானிக்கவியலாமை
ஆகியவற்றை இது விளக்குகிறது. முறைசார் தருக்கத்தில் ஓரளவு பின்புலம் உள்ள
இளநிலை மாணவர்களுக்காக இது எழுதப்பட்டது; எடுத்துக்காட்டாக,
_[forall x](https://forallx.openlogicproject.org)_ தரும் பின்புலம்.

- [திரைப் பதிப்பு (PDF)](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN/releases/latest/download/slc-screen-ta.pdf)
- [அச்சுப் பதிப்பு (PDF)](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN/releases/latest/download/slc-print-ta.pdf)
- [அட்டை (PDF)](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN/releases/latest/download/slc-print-cover-ta.pdf)

இம்மொழிபெயர்ப்பைச் செயற்கை நுண்ணறிவு செய்தது; எந்த மனிதரும் அதைச்
சரிபார்க்கவில்லை. இந்நூலின் முன்னுரை, அத்தியாயச் சுருக்கங்கள், கலைச்சொல்
அகராதி ஆகியவற்றை Claude Opus 5.5 (Anthropic) அதிகபட்ச முயற்சி நிலையில்
(effort max) மொழிபெயர்த்தது; அத்தியாயங்கள் [Open Logic Project இன் தமிழ்
மொழிபெயர்ப்பில்](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN/blob/main/README.md) (KokunoYumeto தொகுப்பு) உள்ளவையே;
அவற்றை மொழிபெயர்த்த மாதிரிகள் அதன் README கோப்பில்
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
- `locale/ta/textbooks/sets-logic-computation/` இல்
  `latexmk -r ../../latexmkrc slc-screen.tex` ஐ, அல்லது வெறுமனே `make` ஐ
  இயக்குங்கள்.

git கொண்டு:
```
git clone https://github.com/OpenLogicProject/OpenLogic.git
cd OpenLogic/assets
git clone https://github.com/OpenLogicProject/portraits.git
git clone https://github.com/OpenLogicProject/photos.git
cd ../locale
git clone https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN.git ta
cd ta/textbooks/sets-logic-computation
latexmk -r ../../latexmkrc slc-screen.tex
```

`slc-screen.tex` திரையில் வாசிப்பதற்கான வண்ணப் பதிப்பையும்
(`slc-screen-ta.pdf`), `slc-print.tex` அச்சிடுவதற்கான கறுப்பு-வெள்ளைப்
பதிப்பையும் (`slc-print-ta.pdf`) உருவாக்குகின்றன. இரண்டும் நூலின்
உள்ளடக்கத்தைக் கொண்ட `slc.tex` ஐ ஏற்றுகின்றன; அது
`locale/ta/content/` இலுள்ள மொழிபெயர்க்கப்பட்ட உரைகளைச் சேர்க்கிறது.

[![கிரியேட்டிவ் காமன்ஸ் உரிமம்](https://mirrors.creativecommons.org/presskit/buttons/88x31/png/by.png)](https://creativecommons.org/licenses/by/4.0/deed.ta)

[ரிச்சர்ட் சாக்](https://richardzach.org/) எழுதிய
_[Sets, Logic, Computation](https://slc.openlogicproject.org/)_
[கிரியேட்டிவ் காமன்ஸ் பெயர்சுட்டுதல் 4.0 பன்னாட்டு
உரிமத்தின்](https://creativecommons.org/licenses/by/4.0/deed.ta) கீழ்
வழங்கப்படுகிறது; இம்மொழிபெயர்ப்பும் அவ்வாறே. அட்டையிலும்
விளக்கப்படங்களிலும் உள்ள உருவப்படங்கள் மேத்யூ லெட்பீட்டர் (Matthew
Leadbeater) வரைந்தவை, CC BY-NC 4.0 உரிமத்தின் கீழ் உள்ளவை;
நிழற்படங்களுக்குத் தனி விதிமுறைகள் உள்ளன; அவை நிழற்படங்களுக்கான
நன்றியுரையில் தரப்பட்டுள்ளன.

---
title: 'கணங்கள், தருக்கம், கணக்கீடு: மேல்தருக்கவியலுக்கு ஒரு திறந்த அறிமுகம்'
lang: ta
author:
- Richard Zach
- Open Logic Project
description: |
  ரிச்சர்ட் சாக்கின் திறந்த மேல்தருக்கவியல் பாடநூலான Sets, Logic, Computation இன், செயற்கை நுண்ணறிவால் செய்யப்பட்ட தமிழ் மொழிபெயர்ப்பு: முதல்தர தருக்கத்தின் நிறுவல் கோட்பாடும் மாதிரிக் கோட்பாடும், நிறைவு தேற்றம், டியூரிங் பொறிகள் வழியான கணிப்புத்தன்மை, முதல்தர தருக்கத்தின் தீர்மானிக்கவியலாமை
---
