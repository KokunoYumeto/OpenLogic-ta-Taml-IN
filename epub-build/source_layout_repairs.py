#!/usr/bin/env python3
"""Bounded source-attested layout repairs for the Tamil graph row and tower.

Preserve every non-whitespace token and every image reference. The original
TeX text supplies the three prose pieces and their actual spaces; both graph
formulas remain the existing native MathML subtrees.
"""
from pathlib import Path
from copy import deepcopy
import hashlib,re
from lxml import etree
from repair_spacing import balanced
X='http://www.w3.org/1999/xhtml';M='http://www.w3.org/1998/Math/MathML';NS={'x':X,'m':M}
def norm(s):return ''.join(s.split())
def apply_source_layout_repairs(root,overlay,slug):
 before=norm(''.join(root.itertext()));images=[n.get('src') for n in root.xpath('.//*[@src]')];report={'graph_intertext':[],'tower_text_label':[],'counterfactual_relation_tokens':0,'generic_proof_alternatives_localized':0}
 if slug=='complete-main':
  repo=Path(overlay).parents[3];source=repo/'translation/content/sets-functions-relations/relations/graphs.tex';text=source.read_text();matches=list(re.finditer(r'\\intertext\{இது ',text));assert len(matches)==1
  content,end=balanced(text,matches[0].start()+len(r'\intertext'));parts=content.split('$');assert len(parts)==5
  assert norm(parts[1])==r"\tuple{V',E}" and norm(parts[3])==r"V'=\{1,2,3\}"
  candidates=root.xpath('.//x:table[contains(@class,"math-image-table")]//m:mstyle[@class="intertext"]',namespaces=NS);assert len(candidates)==1
  node=candidates[0];children=list(node);assert len(children)==5
  for i in [0,2,4]:assert etree.QName(children[i]).localname=='mtext' and not len(children[i]) and norm(''.join(children[i].itertext()))==norm(parts[i])
  for i in [1,3]:assert etree.QName(children[i]).localname=='mstyle' and children[i].get('class')=='math'
  old=next(n for n in node.iterancestors() if etree.QName(n).localname=='math');assert norm(''.join(old.itertext()))==norm(''.join(node.itertext()))
  assert etree.QName(old.getparent()).localname=='td'
  flow=etree.Element('{'+X+'}span',{'class':'intertext-flow'});flow.text=re.sub(r'\s+',' ',parts[0]);flow.tail=old.tail
  for i in [1,3]:
   math=etree.SubElement(flow,'{'+M+'}math',display='inline');style=etree.SubElement(math,'{'+M+'}mstyle',displaystyle='true');formula=deepcopy(children[i]);formula.tail=None;style.append(formula);math.tail=re.sub(r'\s+',' ',parts[i+1])
  assert norm(''.join(old.itertext()))==norm(''.join(flow.itertext()))
  old.getparent().replace(old,flow)
  report['graph_intertext'].append({'unit':'OLP-0017','source':source.relative_to(repo).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_intertext':content,'preserved_formula_sources':[parts[1],parts[3]],'formulas_preserved':2,'native_mathml_roots_before':1,'native_mathml_roots_after':2,'source_prose_spaces_restored':True})
  source=repo/'translation/content/computability/recursive-functions/examples.tex';text=source.read_text();assert text.count(r"\raisebox{1ex}{\text {$y$ $2$'s}}") ==1
  towers=root.xpath('.//m:math[.//m:mo[text()="⋰"]]',namespaces=NS);assert len(towers)==1;tower=towers[0];nodes=list(tower);assert [norm(''.join(n.itertext())) for n in nodes[-5:]]==['}','y','2','’','s']
  brace,y,two,quote,s=nodes[-5:];brace_position=tower.index(brace);tail=s.tail
  for n in [brace,y,two,quote,s]:tower.remove(n)
  raised_brace=etree.Element('{'+M+'}mpadded',voffset='1ex');brace.tail=None;raised_brace.append(brace);tower.insert(brace_position,raised_brace)
  label=etree.Element('{'+M+'}mpadded',voffset='1ex');row=etree.SubElement(label,'{'+M+'}mrow');y.tail=None;two.tail=None;row.append(y);etree.SubElement(row,'{'+M+'}mspace',width='0.333em');row.append(two);etree.SubElement(row,'{'+M+'}mtext').text='’s';label.tail=tail;tower.insert(brace_position+1,label)
  report['tower_text_label'].append({'unit':'OLP-0216','source':source.relative_to(repo).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_label':r"\raisebox{1ex}{\text {$y$ $2$'s}}",'four_nested_powers_preserved':True,'diagonal_ellipsis':'U+22F0','text_space':'mspace width 0.333em','text_suffix':'upright mtext','brace_and_label_raise':'1ex, as source'})
 for n in root.xpath('.//m:mi[text()="□→"]',namespaces=NS):
  n.tag='{'+M+'}mo';n.set('class','MathClass-rel');n.set('form','infix');report['counterfactual_relation_tokens']+=1
 assert report['counterfactual_relation_tokens']==(27 if slug=='complete-main' else 0)
 for n in root.xpath('.//x:img',namespaces=NS):
  if norm(n.get('alt',''))=='Prooftreediagram':n.set('alt','நிறுவல் மரப்படம்');report['generic_proof_alternatives_localized']+=1
 report['complete_proof_image_references']=sum(n.get('alt')=='நிறுவல் மரப்படம்' for n in root.xpath('.//x:img',namespaces=NS))
 assert report['complete_proof_image_references']==(662 if slug=='complete-main' else 82)
 assert before==norm(''.join(root.itertext())),'Source layout repair changed a non-whitespace token'
 assert images==[n.get('src') for n in root.xpath('.//*[@src]')],'Source layout repair changed image references/order'
 return report
