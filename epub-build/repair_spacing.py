#!/usr/bin/env python3
"""Restore source-attested spaces lost at inline MathML boundaries.

The converter infers spaces from DVI positions.  An inline mathematical box
can suppress a real following TeX space.  This adapter uses the converter's
``<!-- l. N -->`` comments and the exact conversion-overlay source, never a
list of guessed Tamil words or a CSS margin.  It changes whitespace only.
"""
from __future__ import annotations
import argparse
import bisect
import collections
import hashlib
import json
import re
import unicodedata
from urllib.parse import urlsplit, unquote
from pathlib import Path
from lxml import etree

M = 'http://www.w3.org/1998/Math/MathML'
X = 'http://www.w3.org/1999/xhtml'
BLOCKS = {'html', 'head', 'body', 'div', 'p', 'section', 'article', 'aside',
          'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'dt', 'dd', 'td', 'th',
          'tr', 'table', 'ol', 'ul', 'dl', 'blockquote', 'figure', 'pre', 'br'}
STYLES = {'emph', 'textit', 'textbf', 'textrm', 'texttt', 'textsf', 'textsl',
          'textup', 'textsc', 'underline', 'mbox', 'texorpdfstring'}
INVISIBLE = {'label', 'index', 'hypertarget', 'protect', 'relax', 'allowbreak'}

def local(n):
    return etree.QName(n).localname if isinstance(n.tag, str) else ''

def canon(s):
    return unicodedata.normalize('NFKC', s).replace('\u2019', "'")

def word(s):
    result=[]
    for char in canon(s):
        if unicodedata.category(char)[0] not in {'L','M','N'}:break
        result.append(char)
    return ''.join(result)

def balanced(s, p):
    if p >= len(s) or s[p] != '{':
        return None
    start = p
    depth = 0
    while p < len(s):
        if s[p] == '%':
            p = skip_comment(s, p)
            continue
        if s[p] == '\\':
            p += 2
            continue
        if s[p] == '{': depth += 1
        elif s[p] == '}':
            depth -= 1
            if not depth: return s[start+1:p], p+1
        p += 1
    return None

def skip_comment(s, p):
    q = s.find('\n', p)
    if q < 0: return len(s)
    q += 1
    # TeX ignores leading blanks of a new physical input line.
    while q < len(s) and s[q] in ' \t': q += 1
    return q

def expand_localized_literal(s, tokens):
    def short(m):
        upper, article, key, suffix = m.groups()
        key = ' '.join(key.split())
        form = 'd' if suffix == 'd' else 'p' if suffix == 's' else 's'
        if (form, key) not in tokens: return m.group(0)
        value = tokens[form, key]
        if article: value = tokens.get(('a', key), '')+' '+value
        value = value.lstrip()
        if upper: value = value[:1].upper()+value[1:]
        return value
    s = re.sub(r'!!(\^)?(a)?\{([^{}]+)\}([sd])?', short, s)
    def native(m):
        form, key = m.groups()
        key = ' '.join(key.split())
        if (form.lower(), key) not in tokens: return m.group(0)
        value = tokens[form.lower(), key]
        return value[:1].upper()+value[1:] if form.isupper() else value
    return re.sub(r'\\printtoken\{([a-zA-Z])\}\{([^{}]+)\}', native, s)

def source_following(s, p, tokens=None, tags=None, depth=0):
    """Read only provable glue and transparent groups after a math span."""
    gap = ''
    gap_start = p
    while p < len(s):
        if s[p] == '%':
            p = skip_comment(s, p)
        elif s[p] in ' \t\r\n':
            gap = gap or ' '
            p += 1
        elif s[p] == '~':
            gap = '\u00a0'
            p += 1
        elif s.startswith('\\ ', p):
            gap = '\u00a0'
            p += 2
        elif s[p] == '}':
            p += 1
        elif s.startswith('{}', p):
            p += 2
        else:
            break
    # A style macro changes presentation but not the next literal word.
    for _ in range(8):
        m = re.match(r'\\([A-Za-z]+)\*?', s[p:p+100])
        if not m: break
        name = m.group(1)
        q = p + m.end()
        while q < len(s) and s[q].isspace(): q += 1
        if name in STYLES and q < len(s) and s[q] == '{':
            p = q + 1
            while p < len(s) and s[p].isspace(): p += 1
            continue
        if name in INVISIBLE:
            if q < len(s) and s[q] == '{':
                a = balanced(s, q)
                if not a: break
                p = a[1]
            else:
                p = q
            # Blank after a control word alone is a terminator, not glue.
            while p < len(s) and s[p].isspace():
                gap = gap or ' '
                p += 1
            continue
        break
    conditional = None
    if tags is not None and depth < 8 and s.startswith('\\iftag', p):
        q = whitespace(s, p+6)
        args = []
        for _ in range(3):
            arg = balanced(s, q)
            if arg is None: break
            args.append((arg[0], q+1, arg[1]-1))
            q = whitespace(s, arg[1])
        if len(args) == 3:
            keys = [k.strip() for k in args[0][0].split(',')]
            if all(k in tags for k in keys):
                chosen = 1 if any(tags[k] for k in keys) else 2
                branch = args[chosen]
                child = source_following(s, branch[1], tokens, tags, depth+1)
                if child['following_offset'] < branch[2]:
                    child['gap'] = gap or child['gap']
                    child['conditional'] = {'tags': keys, 'selected_argument': chosen+1,
                                            'branch_start': branch[1], 'branch_end': branch[2]}
                    child['boundary_source'] = s[gap_start:child['following_offset']+100]
                    return child
    literal = s[p:p+160]
    if tokens is not None: literal = expand_localized_literal(literal, tokens)
    return {'gap': gap, 'word': word(literal), 'following_offset': p,
            'following_literal': literal,
            'boundary_source': s[gap_start:min(len(s), p+100)]}

def whitespace(s, p):
    while p < len(s):
        if s[p].isspace(): p += 1
        elif s[p] == '%': p = skip_comment(s, p)
        else: break
    return p


def localized_tokens(overlay):
    tokens={};tags={}
    for basename in ['tamil-config.sty','tamil-reader-rendering.sty']:
        text=(overlay/basename).read_text()
        for m in re.finditer(r'\\(settexttoken|definetoken)\b',text):
            args=[];p=m.end()
            for _ in range(3):
                pair=balanced(text,whitespace(text,p))
                if pair is None:break
                value,p=pair;args.append(value)
            if len(args)!=3:continue
            a,b,c=args
            if m[1]=='settexttoken':tokens['s',a]=b;tokens['p',a]=c
            else:tokens[a,b]=c
        for m in re.finditer(r'\\tag(true|false)\{([^}]+)\}',text):
            for key in m[2].split(','):
                tags[key.strip()]=m[1]=='true';tags['not'+key.strip()]=m[1]!='true'
    return tokens,tags

def literal_prefix(s):
    out=[]
    for c in canon(s).replace('~',' '):
        if unicodedata.category(c)[0] in {'L','M','N'} or c.isspace() or c in ',;:.!?-—–‘’“”':out.append(c)
        else:break
    return ' '.join(''.join(out).split())

class SourceIndex:
    def __init__(self,overlay):
        self.overlay=Path(overlay);self.files=[];self.items=[];self.by_line=collections.defaultdict(list);self.ancestors=collections.defaultdict(set);self.note_labels={}
        self.tokens,self.tags=localized_tokens(self.overlay)
        repo=self.overlay.parents[3]
        native=repo/'upstream/open-logic-config.sty'
        native_text=native.read_text()
        self.native_math_macros={}
        for match in re.finditer(r'\\DeclareDocumentMacro\s+\\(Cut|FalseCl|FalseInt)\b',native_text):
            pair=balanced(native_text,whitespace(native_text,match.end()))
            if pair is not None and pair[0].lstrip().startswith(r'\ensuremath'):self.native_math_macros[match[1]]=pair[0]
        for text in [native_text]+[f.read_text() for f in (self.overlay.parent/'aux').glob('*-epub-master.tex')]:
            text=re.sub(r'(?<!\\)%[^\n]*','',text)
            for match in re.finditer(r'\\tag(true|false)\{([^}]+)\}',text):
                for key in match[2].split(','):
                    self.tags[key.strip()]=match[1]=='true';self.tags['not'+key.strip()]=match[1]!='true' 
        path_units={};texts={}
        for path in sorted(self.overlay.rglob('*.tex')):
            text=path.read_text();units=set(re.findall(r'^% SEGMENT (OLP-\d{4})-',text,re.M))
            if not units:
                if path.parent!=self.overlay or not path.name.endswith('-notes.tex'):continue
                unit='NOTE:'+path.name
                for label in re.findall(r'\\textbf\{([A-Z][A-Z0-9-]+\.)\}',text):
                    assert label not in self.note_labels,label
                    self.note_labels[label]=unit
            else:
                assert len(units)==1,(path,units)
                unit=next(iter(units))
            path_units[path.resolve()]=unit;texts[unit]=(path,text)
        for unit,(path,text) in texts.items():
            for child in re.findall(r'\\(?:subfile|input)\{([^}]+)\}',text):
                candidate=(path.parent/child).resolve()
                if not candidate.suffix:candidate=candidate.with_suffix('.tex')
                if candidate in path_units:self.ancestors[path_units[candidate]].add(unit)
        for _ in range(12):
            changed=False
            for unit,parents in list(self.ancestors.items()):
                newer=set(parents)
                for parent in parents:newer.update(self.ancestors.get(parent,()))
                if newer!=parents:self.ancestors[unit]=newer;changed=True
            if not changed:break
        for unit,(path,text) in texts.items():
            basename=path.relative_to(self.overlay).as_posix();starts=[0]+[m.end() for m in re.finditer('\n',text)]
            info={'file':basename,'unit':unit,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'inline_spans':0};self.files.append(info)
            def add(a,b,extra=None):
                first=bisect.bisect_right(starts,a);last=bisect.bisect_right(starts,b-1)
                if last-first>80:return
                item={'file':basename,'unit':unit,'start':a,'end':b,'first_line':first,'last_line':last,'math_source':text[a:b],**source_following(text,b,self.tokens,self.tags)}
                if extra:item.update(extra)
                self.items.append(item);info['inline_spans']+=1
                for line in range(first,last+1):self.by_line[unit,line].append(item)
            p=0;opener=None;delimiter=''
            while p<len(text):
                c=text[p]
                if c=='%':
                    q=text.find('\n',p);p=len(text) if q<0 else q+1;continue
                if c=='\\':
                    if text.startswith(r'\verb',p):
                        q=p+5
                        if q<len(text) and text[q]=='*':q+=1
                        if q<len(text) and not text[q].isalpha():
                            end=text.find(text[q],q+1)
                            if end>=0:p=end+1;continue
                    if text.startswith(r'\(',p) and opener is None:opener,delimiter=p,r'\(';p+=2;continue
                    if text.startswith(r'\)',p) and delimiter==r'\(':add(opener,p+2);opener,delimiter=None,'';p+=2;continue
                    p+=2;continue
                if c=='$':
                    this='$$' if text.startswith('$$',p) else '$'
                    if opener is None:opener,delimiter=p,this
                    elif delimiter==this:
                        if this=='$':add(opener,p+1)
                        opener,delimiter=None,''
                    p+=len(this);continue
                p+=1
            # These native ensuremath rule names consume their lexical blank.
            # A source-written separator before a following literal word is
            # projected as a reader separator; this is recorded distinctly
            # from lost TeX glue and changes no translated token.
            for match in re.finditer(r'\\(Cut|FalseCl|FalseInt)\b',text):
                if match[1] in self.native_math_macros and text[match.end():match.end()+1].isspace():
                    add(match.start(),match.end(),{'kind':'native-math-macro-source-separator','native_definition':self.native_math_macros[match[1]],'decision':'TA-D020'})
            # A collected macro argument's expansion carries its closing line.
            macros={'iftag':3,'iftoggle':3,'tagitem':3,'oliflabeldef':3,'footnote':1,'footnotetext':1,'emph':1,'textit':1,'textbf':1,'texttt':1,'section':1,'subsection':1,'chapter':1,'olsection':1,'olchapter':1,'title':1}
            fileitems=[v for v in self.items if v['unit']==unit]
            for match in re.finditer(r'\\('+'|'.join(macros)+r')\b\*?',text):
                q=whitespace(text,match.end())
                if q<len(text) and text[q]=='[':
                    end=text.find(']',q+1)
                    if end<0:continue
                    q=whitespace(text,end+1)
                valid=True
                for _ in range(macros[match[1]]):
                    q=whitespace(text,q);pair=balanced(text,q)
                    if pair is None:
                        token=re.match(r'\\[A-Za-z@]+|\\.|.',text[q:q+100],re.S)
                        if token is None:valid=False;break
                        q+=token.end()
                    else:q=pair[1]
                if not valid:continue
                line=bisect.bisect_right(starts,q-1)
                for item in fileitems:
                    if match.start()<=item['start']<item['end']<=q and item not in self.by_line[unit,line]:self.by_line[unit,line].append(item)
    def candidates(self,line,unit,following):
        target=word(following)
        if not target or unit is None:return []
        eligible={unit}|self.ancestors.get(unit,set())
        candidates=[v for u in eligible for v in self.by_line.get((u,line),()) if v['word']==target]
        if len(candidates)>1:
            output=literal_prefix(following);scores=[]
            for candidate in candidates:
                common=0
                for left,right in zip(literal_prefix(candidate['following_literal']),output):
                    if left!=right:break
                    common+=1
                scores.append(common)
            longest=max(scores);candidates=[v for v,score in zip(candidates,scores) if score==longest]
        return candidates

def stream(root,note_labels=None):
    current_line=None;current_unit=None;note_units={};scan_unit=None
    for n in root.iter():
        if not isinstance(n.tag,str):continue
        identifier=n.get('id','')
        if re.fullmatch(r'unit-OLP-\d{4}',identifier):scan_unit=identifier[5:]
        href=n.get('href','')
        if scan_unit and re.fullmatch(r'#fn[^#]+',href) and not href.endswith('-bk'):note_units[href[1:]]=scan_unit
    def walk(n):
        nonlocal current_line,current_unit
        if isinstance(n,etree._Comment):
            m=re.search(r'\bl\.\s*(\d+)',n.text or '')
            if m:current_line=int(m[1])
            return
        if not isinstance(n.tag,str):return
        tag=local(n);identifier=n.get('id','');saved_unit=current_unit;restore_unit=False
        if 'footnotetext' in n.get('class','').split():
            owners={note_units[c.get('id')] for c in n.iter() if isinstance(c.tag,str) and c.get('id') in note_units}
            assert len(owners)<=1,owners
            if owners:current_unit=next(iter(owners));restore_unit=True
        if re.fullmatch(r'unit-OLP-\d{4}',identifier):current_unit=identifier[5:]
        if tag in {'strong','b'} and ''.join(n.itertext()).strip() in (note_labels or {}):current_unit=note_labels[''.join(n.itertext()).strip()]
        if tag in {'script','style','annotation'}:return
        if tag=='math':yield ('math',n,current_line,current_unit);return
        if tag in {'img','svg'}:yield ('opaque',n,current_line,current_unit);return
        if tag in BLOCKS:yield ('block',n,current_line,current_unit)
        if n.text:yield ('text',(n,'text'),current_line,current_unit)
        for c in n:
            yield from walk(c)
            if c.tail:yield ('text',(c,'tail'),current_line,current_unit)
        if tag in BLOCKS:yield ('block',n,current_line,current_unit)
        if restore_unit:current_unit=saved_unit
    body=root.find('{'+X+'}body')
    yield from walk(body if body is not None else root)

def repair_math_spacing(root,index,document=''):
    before=''.join(''.join(root.itertext()).split());events=list(stream(root,index.note_labels))
    report={'document':document,'source_files':index.files,'restored':[],'unresolved':[],'source_attested_no_space':[],'counts':{}}
    for i,(kind,node,line,unit) in enumerate(events):
        if kind!='math' or node.get('display')!='inline':continue
        if i+1>=len(events) or events[i+1][0]!='text':continue
        target,attr=events[i+1][1];value=getattr(target,attr)
        if not value or not value[0].isalnum():continue
        following=value
        for kind2,payload2,_,_ in events[i+2:]:
            if kind2!='text' or len(following)>200:break
            target2,attr2=payload2;following+=getattr(target2,attr2) or ''
        found=index.candidates(line,unit,following)
        rec={'unit':unit,'line':line,'math_text':''.join(node.itertext()),'following_text':following[:160],'xpath':root.getroottree().getpath(node),'source_candidates':found}
        gaps={v['gap'] for v in found}
        if found and len(gaps)==1 and '' not in gaps:
            gap=next(iter(gaps));setattr(target,attr,gap+value);rec['inserted']='NBSP' if gap=='\u00a0' else 'SPACE';report['restored'].append(rec)
        elif found and gaps=={''}:report['source_attested_no_space'].append(rec)
        else:rec['reason']='ambiguous-source-boundary' if found else 'no-exact-source-boundary';report['unresolved'].append(rec)
    assert before==''.join(''.join(root.itertext()).split()),'Non-whitespace token changed'
    report['counts']={k:len(report[k]) for k in ['restored','unresolved','source_attested_no_space']}
    return report
