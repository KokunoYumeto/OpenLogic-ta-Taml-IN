"""Project unsupported MathML mglyph images to visible XHTML/SVG layouts.

Only formulas containing images are projected. Image-free mathematical
subtrees remain native MathML, including fractions/scripts and annotated
arrows; source table rows/cells and image order are retained. No SVG geometry
is changed. Every body text token and every image reference is checked.
"""
from copy import deepcopy
from collections import Counter
from lxml import etree

X='http://www.w3.org/1999/xhtml';M='http://www.w3.org/1998/Math/MathML'
NS={'m':M}

CSS='''
.math-image-layout{display:inline-flex;align-items:center;vertical-align:middle;gap:0;max-width:100%}
.math-image-layout.display{display:flex;justify-content:flex-start;margin:.6em 0;overflow-x:auto}
.math-image-layout.display>:first-child{margin-left:auto}
.math-image-layout.display>:last-child{margin-right:auto}
.math-image-sequence{display:inline-flex;align-items:center;vertical-align:middle;flex-wrap:nowrap}
.math-image-layout img{height:auto;vertical-align:middle;flex-shrink:0}
.math-image-layout img.math-symbol{width:1em;height:auto;max-width:none}
.math-image-space{display:inline-block;flex-shrink:0}
.math-image-table{border-collapse:collapse;margin:.4em auto;max-width:100%;width:auto}
.math-image-table td{vertical-align:middle;padding:.25em .35em;border:0}
.math-image-table math{vertical-align:middle}
'''

def local(n):return etree.QName(n).localname if isinstance(n.tag,str) else ''
def visible(n):
    if not isinstance(n.tag,str) or local(n) in {'script','style','annotation'}:return ''
    return (n.text or '')+''.join(visible(c)+(c.tail or '') for c in n)
def glyphs(n):return n.xpath('.//m:mglyph',namespaces=NS)
def has_glyph(n):return local(n)=='mglyph' or bool(glyphs(n))
def attrs(old,new):
    for key in ['id','class','style','title']:
        if old.get(key):new.set(key,old.get(key))
    if old.get('href') or old.get('{http://www.w3.org/1999/xlink}href'):
        raise ValueError('Image-bearing layout has a link requiring explicit preservation')
def add_style(n,s):n.set('style',(n.get('style','').rstrip(';')+';'+s).strip(';'))
def add_text(n,text):
    if not text:return
    if len(n):n[-1].tail=(n[-1].tail or '')+text
    else:n.text=(n.text or '')+text

def project_visible_math_images(root):
    before=''.join(visible(root).split());source_images=[n.get('src') for n in root.xpath('.//m:mglyph',namespaces=NS)]
    receipts=[];counts=Counter()
    def math_run(pieces,context):
        math=etree.Element('{'+M+'}math',display='inline')
        inherited={}
        for ancestor in list(context.iterancestors())[::-1]+[context]:
            if not isinstance(ancestor.tag,str) or etree.QName(ancestor).namespace!=M:continue
            for key in ['displaystyle','scriptlevel','mathvariant','mathsize','mathcolor','mathbackground']:
                if ancestor.get(key) is not None:inherited[key]=ancestor.get(key)
        parent=etree.SubElement(math,'{'+M+'}mstyle',attrib=inherited) if inherited else math
        row=etree.SubElement(parent,'{'+M+'}mrow')
        for n in pieces:row.append(deepcopy(n))
        return math
    def children(old,new):
        add_text(new,old.text)
        pending=[]
        def flush():
            if not pending:return
            if any(visible(piece).strip() for piece in pending):new.append(math_run(pending,old))
            else:
                # Empty equation-number placeholders are layout, not formulas.
                # Preserve any target anchors without inventing empty math.
                for piece in pending:
                    for anchor in piece.iter():
                        if isinstance(anchor.tag,str) and anchor.get('id'):
                            new.append(etree.Element('{'+X+'}span',id=anchor.get('id')))
            pending.clear()
        for child in old:
            if not isinstance(child.tag,str):
                add_text(new,child.tail);continue
            tag=local(child)
            if has_glyph(child) or tag=='mspace':
                flush();new.append(convert(child));add_text(new,child.tail)
            else:
                clone=deepcopy(child);tail=clone.tail;clone.tail=None;pending.append(clone)
                if tail and tail.strip():flush();add_text(new,tail)
                elif tail:clone.tail=tail
        flush()
    def convert(node):
        tag=local(node)
        if tag=='mglyph':
            n=etree.Element('{'+X+'}img',src=node.get('src',''),alt=node.get('alt',''))
            n.set('class','math-symbol' if node.get('src','').startswith('stmary') else 'math-diagram')
            if n.get('alt') in {'Prooftreediagram','Proof tree diagram','நிறுவல்மரப்படம்'}:n.set('alt','நிறுவல் மரப்படம்')
            counts['mglyph_to_visible_svg_image']+=1;return n
        if tag=='mspace':
            n=etree.Element('{'+X+'}span',{'class':'math-image-space'});attrs(node,n)
            width=node.get('width','0em');add_style(n,'width:'+width)
            n.text=node.text
            counts['math_spacing_preserved_in_css']+=1;return n
        if tag=='mtable':
            table=etree.Element('{'+X+'}table');attrs(node,table);table.set('class','math-image-table '+table.get('class',''))
            if node.get('frame')=='solid':add_style(table,'border:1px solid currentColor')
            body=etree.SubElement(table,'{'+X+'}tbody');rowlines=node.get('rowlines','').split();collines=node.get('columnlines','').split();columns=node.get('columnalign','center').split()
            rows=[c for c in node if isinstance(c.tag,str)]
            for index,row in enumerate(rows):
                if local(row) not in {'mtr','mlabeledtr'}:raise ValueError('Unexpected image-bearing mathematical table child '+local(row))
                tr=etree.SubElement(body,'{'+X+'}tr');attrs(row,tr)
                if index<len(rows)-1 and rowlines and rowlines[min(index,len(rowlines)-1)] in {'solid','dashed'}:add_style(tr,'border-bottom:1px '+rowlines[min(index,len(rowlines)-1)]+' currentColor')
                col=0
                for cell in row:
                    if not isinstance(cell.tag,str):continue
                    if local(cell)!='mtd':raise ValueError('Unexpected mathematical row cell '+local(cell))
                    td=etree.SubElement(tr,'{'+X+'}td');attrs(cell,td)
                    align=cell.get('columnalign') or columns[min(col,len(columns)-1)]
                    if align in {'left','right','center'}:add_style(td,'text-align:'+align)
                    span=int(cell.get('columnspan','1'))
                    if span>1:td.set('colspan',str(span))
                    if cell.get('rowspan'):td.set('rowspan',cell.get('rowspan'))
                    linecol=col+span-1
                    if linecol<len(collines) and collines[linecol] in {'solid','dashed'}:add_style(td,'border-right:1px '+collines[linecol]+' currentColor')
                    children(cell,td);col+=span
                tr.tail=row.tail
            counts['math_image_tables_to_xhtml_tables']+=1;return table
        if tag not in {'math','mrow','mstyle','mo','mi','mtext'}:
            raise ValueError('Image is nested in unsupported mathematical operator '+tag)
        contains_table=bool(node.xpath('.//m:mtable',namespaces=NS))
        n=etree.Element('{'+X+'}div' if contains_table else '{'+X+'}span');attrs(node,n)
        n.set('class',('math-image-layout' if tag=='math' else 'math-image-sequence')+(' display' if node.get('display')=='block' else '')+' '+n.get('class',''))
        children(node,n);return n
    for math in list(root.xpath('.//m:math[.//m:mglyph]',namespaces=NS)):
        if math.getparent() is None:continue
        parent=math.getparent();old_images=[g.get('src') for g in glyphs(math)];old=etree.tostring(math)
        new=convert(math);new.tail=math.tail
        if local(new)=='div' and local(parent)=='p':
            # Split the containing paragraph so a real table remains valid flow.
            grand=parent.getparent();assert grand is not None
            index=parent.index(math);after=etree.Element('{'+X+'}p');after.text=new.tail;new.tail=None;after.tail=parent.tail;parent.tail=None
            for following in list(parent)[index+1:]:parent.remove(following);after.append(following)
            parent.remove(math);pos=grand.index(parent);grand.insert(pos+1,new);grand.insert(pos+2,after)
            counts['paragraphs_split_around_image_table']+=1
        else:parent.replace(math,new)
        import hashlib
        receipts.append({'original_math_id':math.get('id'),'display':math.get('display','inline'),'svg_references':old_images,'original_sha256':hashlib.sha256(old).hexdigest(),'projected_sha256':hashlib.sha256(etree.tostring(new)).hexdigest()})
    assert not root.xpath('.//m:mglyph',namespaces=NS),'Unprojected invisible image glyph'
    after=''.join(visible(root).split());assert before==after,'Image projection changed visible mathematical/prose tokens'
    projected=[n.get('src') for n in root.xpath('.//x:img[contains(@class,"math-diagram") or contains(@class,"math-symbol")]',namespaces={'x':X})]
    assert projected==source_images,'Image projection changed image order or references'
    return {'counts':dict(counts),'formula_layouts':receipts,'body_tokens_preserved':True,'svg_order_preserved':True}
