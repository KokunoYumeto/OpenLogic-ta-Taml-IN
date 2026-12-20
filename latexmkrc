# முழு உரை, பாடநூல்கள், பகுதிகள் ஆகியவற்றுக்கான latexmk அமைப்புகள்
$pdf_mode = 5;

# PDF பெயரில் மொழியைச் சேர்க்கவும்: open-logic-complete-ta.pdf
$jobname = '%A-ta';

# பாடநூல்களின் கலைச்சொல் அகராதி
add_cus_dep('glo','gls',0,'olgloss');
sub olgloss {
  my ($base)=@_;
  return system('makeindex','-s',"$base.ist",'-t',"$base.glg",'-o',"$base.gls","$base.glo");
}
