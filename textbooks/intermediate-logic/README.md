# இடைநிலைத் தருக்கம்

_இடைநிலைத் தருக்கம்_ என்பது, மைக்கேல் ஹாலெட்டும் ரிச்சர்ட் சாக்கும் எழுதிய
_[Intermediate Logic](https://builds.openlogicproject.org/textbooks/intermediate-logic/)_
என்ற பாடநூலின் தமிழ் மொழிபெயர்ப்பு. அடிப்படைக் கணக் கோட்பாடு, முதல்தர
தருக்கம், கோடலின் முழுமையின்மைத் தேற்றங்கள் பற்றிய இந்நூல், மெக்கில்
பல்கலைக்கழகத்தின் Intermediate Logic பாடநெறிக்காக, Open Logic Project ஐ
அடிப்படையாகக் கொண்டு உருவாக்கப்பட்டது.

இம்மொழிபெயர்ப்பைச் செயற்கை நுண்ணறிவு செய்தது; எந்த மனிதரும் அதைச்
சரிபார்க்கவில்லை. இந்நூலுக்கே உரிய உரைகளை Claude Opus 5.5 (Anthropic)
மொழிபெயர்த்தது: 1 முதல் 12 வரையிலான அத்தியாயச் சுருக்கங்கள்,
_கணங்கள், தருக்கம், கணக்கீடு_ இன் தமிழ் மொழிபெயர்ப்பில் உள்ளவையே; அவை
அதிகபட்ச முயற்சி நிலையில் (effort max) மொழிபெயர்க்கப்பட்டன. மற்ற உரைகள்
(14, 16, 17, 19 ஆம் அத்தியாயச் சுருக்கங்கள் _முழுமையின்மையும்
கணிப்புத்தன்மையும்_ இன் தமிழ் மொழிபெயர்ப்பிலிருந்து எடுக்கப்பட்டவை)
மிக உயர் முயற்சி நிலையில் (effort xhigh) மொழிபெயர்க்கப்பட்டன.
அத்தியாயங்கள் [Open Logic Project இன் தமிழ்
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
- `locale/ta/textbooks/intermediate-logic/` இல்
  `latexmk -r ../../latexmkrc il-screen.tex` ஐ, அல்லது வெறுமனே `make` ஐ
  இயக்குங்கள்.

git கொண்டு:
```
git clone https://github.com/OpenLogicProject/OpenLogic.git
cd OpenLogic/assets
git clone https://github.com/OpenLogicProject/portraits.git
git clone https://github.com/OpenLogicProject/photos.git
cd ../locale
git clone https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN.git ta
cd ta/textbooks/intermediate-logic
latexmk -r ../../latexmkrc il-screen.tex
```

`il-screen.tex` திரையில் வாசிப்பதற்கான வண்ணப் பதிப்பையும்
(`il-screen-ta.pdf`), `il-print.tex` அச்சிடுவதற்கான கறுப்பு-வெள்ளைப்
பதிப்பையும் (`il-print-ta.pdf`) உருவாக்குகின்றன. இரண்டும் நூலின்
உள்ளடக்கத்தைக் கொண்ட `il.tex` ஐ ஏற்றுகின்றன; அது
`locale/ta/content/` இலுள்ள மொழிபெயர்க்கப்பட்ட உரைகளைச் சேர்க்கிறது.

[![கிரியேட்டிவ் காமன்ஸ் உரிமம்](https://mirrors.creativecommons.org/presskit/buttons/88x31/png/by.png)](https://creativecommons.org/licenses/by/4.0/deed.ta)

[மைக்கேல் ஹாலெட்](https://www.mcgill.ca/philosophy/michael-frank-hallett),
[ரிச்சர்ட் சாக்](https://richardzach.org/) ஆகியோர் எழுதிய
_[Intermediate Logic](https://builds.openlogicproject.org/textbooks/intermediate-logic/)_
[கிரியேட்டிவ் காமன்ஸ் பெயர்சுட்டுதல் 4.0 பன்னாட்டு
உரிமத்தின்](https://creativecommons.org/licenses/by/4.0/deed.ta) கீழ்
வழங்கப்படுகிறது; இம்மொழிபெயர்ப்பும் அவ்வாறே. அட்டையிலும் விளக்கப்படங்களிலும் உள்ள உருவப்படங்கள் மேத்யூ லெட்பீட்டர் (Matthew
Leadbeater) வரைந்தவை, CC BY-NC 4.0 உரிமத்தின் கீழ் உள்ளவை;
நிழற்படங்களுக்குத் தனி விதிமுறைகள் உள்ளன; அவை நிழற்படங்களுக்கான
நன்றியுரையில் தரப்பட்டுள்ளன.

---
title: 'இடைநிலைத் தருக்கம்: ஒரு திறந்த அறிமுகம்'
lang: ta
author:
- Michael Hallett
- Richard Zach
- Open Logic Project
description: |
  மைக்கேல் ஹாலெட், ரிச்சர்ட் சாக் ஆகியோரின் திறந்த பாடநூலான Intermediate Logic இன், செயற்கை நுண்ணறிவால் செய்யப்பட்ட தமிழ் மொழிபெயர்ப்பு: அடிப்படைக் கணக் கோட்பாடு, முதல்தர தருக்கம், கோடலின் முழுமையின்மைத் தேற்றங்கள்
---
