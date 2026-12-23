#!/usr/bin/env python3
"""Tạo các văn bản nội bộ (tự soạn): điều lệ, uỷ quyền, quyết định, biên bản họp.

Chạy: python3 van_ban.py      (cần: pip install python-docx)
Ngôn ngữ soạn nhanh, mỗi dòng 1 đoạn:
  ## Chương      # Điều (tự đánh số)      ^ canh giữa đậm      ~ canh giữa nghiêng      > canh phải nghiêng
  {{...}} một mình 1 dòng: lệnh/trường    | a | b  hàng bảng (hàng đầu là tiêu đề)      @trái@phải  khối chữ ký
"""
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../wp-content/themes/flatsome-dichvu/assets/ho-so')
QH = '^CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\n^Độc lập - Tự do - Hạnh phúc\n^———————\n'


def build(name, src):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(3), Cm(2), Cm(2), Cm(2)
    st = d.styles['Normal']
    st.font.name, st.font.size = 'Times New Roman', Pt(13)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.line_spacing = 1.15
    n = 0
    table = None

    def para(text, align=A.JUSTIFY, bold=False, italic=False, indent=True, cell=None, keep=False):
        p = cell.paragraphs[0] if cell is not None and not cell.paragraphs[0].text else (cell or d).add_paragraph()
        p.alignment = align
        if indent and align == A.JUSTIFY:
            p.paragraph_format.first_line_indent = Cm(1)
        p.paragraph_format.keep_with_next = keep
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        return p

    for line in src.strip().split('\n'):
        line = line.rstrip()
        if line.startswith('| '):
            cells = [c.strip() for c in line[2:].split(' | ')]
            if table is None:
                table = d.add_table(0, len(cells))
                table.style = 'Table Grid'
                table.autofit = False
                wide = {4: (1.4, 9.1, 2.5, 3), 5: (1.4, 5.1, 3.5, 3.5, 2.5), 3: (1.4, 9.1, 5.5)}[len(cells)]
                if 'Mã ngành' not in line and len(cells) == 4:
                    wide = (1.4, 7.1, 4.5, 3)
                for col, cm in zip(table.columns, wide):
                    col.width = Cm(cm)
                head = True
            row = table.add_row()
            row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            for c, t, cm in zip(row.cells, cells, wide):
                c.width = Cm(cm)
                para(t, A.CENTER if head else A.LEFT, bold=head, indent=False, cell=c)
            if head:
                h = OxmlElement('w:tblHeader')
                row._tr.get_or_add_trPr().append(h)
            head = False
            continue
        table = None
        if line.startswith('@'):
            t = d.add_table(1, 2)
            t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            quochieu = 'CỘNG HÒA' in line
            t.autofit = False
            for col, cm in zip(t.columns, (6.3, 9.7) if quochieu else (8, 8)):
                col.width = Cm(cm)
            for c, block, cm in zip(t.rows[0].cells, line[1:].split('@'), (6.3, 9.7) if quochieu else (8, 8)):
                c.width = Cm(cm)
                for k, x in enumerate(block.split('\\n')):
                    pp = para(x, A.CENTER, bold=k == 0 or x.startswith('{{'), italic=x.startswith('('), indent=False, cell=c)
                    if quochieu:
                        pp.runs[0].font.size = Pt(12)
        elif line.startswith('## '):
            para(line[3:].upper(), A.CENTER, bold=True, keep=True).paragraph_format.space_before = Pt(10)
        elif line.startswith('# '):
            n += 1
            para('Điều %d. %s' % (n, line[2:]), bold=True, keep=True)
        elif line.startswith('^'):
            para(line[1:], A.CENTER, bold=True)
        elif line.startswith('~'):
            para(line[1:], A.CENTER, italic=True)
        elif line.startswith('>'):
            para(line[1:], A.RIGHT, italic=True)
        elif line.startswith('*'):
            para(line[1:], bold=True)
        else:
            para(line)
    d.core_properties.author = ''
    d.core_properties.comments = ''
    d.save(os.path.join(OUT, name + '.docx'))


NGAY = '>{{noi_ky}}, ngày {{nk.d}} tháng {{nk.m}} năm {{nk.y}}\n'

NGANH = '''# Ngành, nghề kinh doanh
Công ty kinh doanh các ngành, nghề sau đây:
| STT | Tên ngành | Mã ngành | Ngành chính
| {{#nganh}}{{.stt}} | {{.ten}} | {{.ma}} | {{.chinh?}}
Đối với ngành, nghề đầu tư kinh doanh có điều kiện, Công ty chỉ hoạt động khi đáp ứng đủ điều kiện theo quy định của pháp luật và bảo đảm duy trì các điều kiện đó trong suốt quá trình hoạt động.
'''

CHUNG = '''## Chương I. Quy định chung
# Tư cách pháp nhân, phạm vi trách nhiệm
Công ty là pháp nhân độc lập, có tư cách pháp nhân kể từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp, hoạt động theo Luật Doanh nghiệp, các quy định khác của pháp luật và Điều lệ này.
%s
# Tên và trụ sở
1. Tên Công ty viết bằng tiếng Việt: {{TEN}}
2. Tên Công ty viết bằng tiếng nước ngoài (nếu có): {{ten_nn}}
3. Tên Công ty viết tắt (nếu có): {{ten_vt}}
4. Địa chỉ trụ sở chính: {{ts.full}}
5. Công ty có thể lập chi nhánh, văn phòng đại diện, địa điểm kinh doanh trong nước và nước ngoài theo quy định của pháp luật.
''' + NGANH + '''# Người đại diện theo pháp luật
1. Công ty có 01 người đại diện theo pháp luật, giữ chức danh: {{dd.cd}}.
2. Người đại diện theo pháp luật nhân danh Công ty thực hiện các quyền và nghĩa vụ phát sinh từ giao dịch của Công ty; đại diện cho Công ty với tư cách người yêu cầu giải quyết việc dân sự, nguyên đơn, bị đơn, người có quyền lợi, nghĩa vụ liên quan trước Trọng tài, Tòa án và các quyền, nghĩa vụ khác theo quy định của pháp luật.
3. Người đại diện theo pháp luật có trách nhiệm thực hiện quyền và nghĩa vụ được giao một cách trung thực, cẩn trọng, tốt nhất nhằm bảo đảm lợi ích hợp pháp của Công ty; không lạm dụng địa vị, chức vụ, thông tin, tài sản của Công ty để tư lợi; chịu trách nhiệm cá nhân đối với thiệt hại của Công ty do vi phạm các trách nhiệm này.
4. Công ty phải bảo đảm luôn có ít nhất một người đại diện theo pháp luật cư trú tại Việt Nam. Khi người đại diện theo pháp luật xuất cảnh khỏi Việt Nam thì phải ủy quyền bằng văn bản cho cá nhân khác cư trú tại Việt Nam thực hiện quyền và nghĩa vụ của mình.
'''

CUOI = '''## Chương IV. Tài chính, kế toán và phân chia lợi nhuận
# Năm tài chính và chế độ kế toán
1. Năm tài chính bắt đầu từ ngày 01 tháng 01 và kết thúc vào ngày 31 tháng 12 hằng năm. Năm tài chính đầu tiên bắt đầu từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp.
2. Công ty tổ chức công tác kế toán, lập và nộp báo cáo tài chính trung thực, chính xác, đúng thời hạn theo quy định của pháp luật về kế toán, thuế.
# Phân chia lợi nhuận và xử lý lỗ
%s
# Quỹ và lương
1. Công ty có thể trích lập các quỹ từ lợi nhuận sau thuế; mức trích và việc sử dụng quỹ do %s quyết định phù hợp với quy định của pháp luật.
2. Tiền lương, thù lao, thưởng của người quản lý được trả theo kết quả và hiệu quả kinh doanh, được tính vào chi phí kinh doanh theo quy định của pháp luật về thuế thu nhập doanh nghiệp và thể hiện thành mục riêng trong báo cáo tài chính hằng năm.
## Chương V. Tổ chức lại, giải thể và điều khoản thi hành
# Các trường hợp giải thể
Công ty giải thể trong các trường hợp sau đây:
1. Theo nghị quyết, quyết định của %s;
2. Công ty không còn đủ số lượng thành viên, cổ đông tối thiểu theo quy định của Luật Doanh nghiệp trong thời hạn 06 tháng liên tục mà không làm thủ tục chuyển đổi loại hình doanh nghiệp (nếu thuộc trường hợp áp dụng);
3. Bị thu hồi Giấy chứng nhận đăng ký doanh nghiệp, trừ trường hợp Luật Quản lý thuế có quy định khác.
Công ty chỉ được giải thể khi bảo đảm thanh toán hết các khoản nợ, nghĩa vụ tài sản khác và không trong quá trình giải quyết tranh chấp tại Tòa án hoặc Trọng tài.
# Thanh lý tài sản
Khi giải thể, các khoản nợ được thanh toán theo thứ tự: nợ lương, trợ cấp thôi việc, bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp theo quy định của pháp luật và các quyền lợi khác của người lao động theo thỏa ước lao động tập thể, hợp đồng lao động đã ký kết; nợ thuế; các khoản nợ khác. Phần còn lại sau khi đã thanh toán chi phí giải thể và các khoản nợ %s.
# Giải quyết tranh chấp nội bộ
Tranh chấp phát sinh trong nội bộ Công ty được giải quyết trước hết bằng thương lượng, hòa giải. Trường hợp không hòa giải được thì mỗi bên có quyền yêu cầu Tòa án có thẩm quyền giải quyết theo quy định của pháp luật.
# Sửa đổi, bổ sung Điều lệ
%s
# Hiệu lực
1. Điều lệ này có hiệu lực kể từ ngày Công ty được cấp Giấy chứng nhận đăng ký doanh nghiệp.
2. Những vấn đề chưa được quy định trong Điều lệ này được thực hiện theo Luật Doanh nghiệp và quy định của pháp luật có liên quan. Trường hợp Điều lệ có nội dung khác với quy định bắt buộc của pháp luật thì áp dụng quy định của pháp luật.
3. Điều lệ được lập tại {{noi_ky}}, ngày {{nk.d}} tháng {{nk.m}} năm {{nk.y}}.
'''

CANCU = '''Căn cứ Luật Doanh nghiệp số 59/2020/QH14 ngày 17/6/2020, được sửa đổi, bổ sung bởi Luật số 03/2022/QH15 và Luật số 76/2025/QH15;
'''

GD = '''# Giám đốc, Tổng giám đốc
1. Giám đốc hoặc Tổng giám đốc do %s bổ nhiệm hoặc thuê với nhiệm kỳ không quá 05 năm, có thể được bổ nhiệm lại với số nhiệm kỳ không hạn chế; là người điều hành hoạt động kinh doanh hằng ngày của Công ty, chịu trách nhiệm trước pháp luật và trước %s về việc thực hiện quyền và nghĩa vụ của mình.
2. Giám đốc hoặc Tổng giám đốc có quyền và nghĩa vụ: tổ chức thực hiện nghị quyết, quyết định của %s; quyết định các vấn đề liên quan đến hoạt động kinh doanh hằng ngày; tổ chức thực hiện kế hoạch kinh doanh và phương án đầu tư; ban hành quy chế quản lý nội bộ thuộc thẩm quyền; bổ nhiệm, miễn nhiệm người quản lý trong Công ty, trừ chức danh thuộc thẩm quyền của %s; ký hợp đồng nhân danh Công ty, trừ trường hợp thuộc thẩm quyền của %s; kiến nghị phương án sử dụng lợi nhuận, xử lý lỗ; tuyển dụng lao động; quyền và nghĩa vụ khác theo quy định của pháp luật và hợp đồng lao động.
3. Giám đốc hoặc Tổng giám đốc phải có đủ năng lực hành vi dân sự, không thuộc đối tượng không được quản lý doanh nghiệp theo Luật Doanh nghiệp, có trình độ chuyên môn, kinh nghiệm trong quản trị kinh doanh của Công ty.
'''

# ---------------- Điều lệ TNHH 1 thành viên (chủ sở hữu là cá nhân) ----------------
CSH = 'Chủ sở hữu'
build('dieu-le-1tv', QH + '''^ĐIỀU LỆ
^{{TEN}}
''' + CANCU + '''Chủ sở hữu Công ty ban hành Điều lệ tổ chức và hoạt động của {{TEN}} (sau đây gọi là "Công ty") với các nội dung sau:
''' + CHUNG % 'Công ty là công ty trách nhiệm hữu hạn một thành viên. Chủ sở hữu chịu trách nhiệm về các khoản nợ và nghĩa vụ tài sản khác của Công ty trong phạm vi số vốn điều lệ. Công ty không được phát hành cổ phần, trừ trường hợp để chuyển đổi thành công ty cổ phần; được phát hành trái phiếu theo quy định của pháp luật.' + '''## Chương II. Vốn điều lệ và chủ sở hữu
# Chủ sở hữu Công ty
Họ và tên: {{csh.HOTEN}}
Ngày sinh: {{csh.ns}}    Giới tính: {{csh.gt}}    Dân tộc: {{csh.dt2}}    Quốc tịch: {{csh.qt}}
Số định danh cá nhân: {{csh.cccd}}
Địa chỉ liên lạc: {{csh.dcll}}
# Vốn điều lệ
1. Vốn điều lệ của Công ty là {{von}} đồng (bằng chữ: {{von_chu}}), do Chủ sở hữu góp 100% bằng: {{taisan}}.
2. Chủ sở hữu phải góp đủ và đúng loại tài sản đã cam kết khi đăng ký thành lập doanh nghiệp trong thời hạn 90 ngày kể từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp, không kể thời gian vận chuyển, nhập khẩu tài sản góp vốn, thực hiện thủ tục hành chính để chuyển quyền sở hữu tài sản.
3. Trường hợp không góp đủ vốn điều lệ trong thời hạn quy định, Chủ sở hữu phải đăng ký thay đổi vốn điều lệ bằng giá trị số vốn đã góp trong thời hạn 30 ngày kể từ ngày cuối cùng phải góp đủ vốn; và chịu trách nhiệm tương ứng với phần vốn góp đã cam kết đối với các nghĩa vụ tài chính phát sinh trước ngày cuối cùng Công ty đăng ký thay đổi vốn điều lệ.
# Tăng, giảm vốn điều lệ
1. Công ty tăng vốn điều lệ thông qua việc Chủ sở hữu góp thêm vốn hoặc huy động thêm vốn góp của người khác. Trường hợp huy động thêm phần vốn góp của người khác, Công ty phải tổ chức quản lý theo loại hình công ty trách nhiệm hữu hạn hai thành viên trở lên hoặc công ty cổ phần.
2. Công ty giảm vốn điều lệ trong các trường hợp: hoàn trả một phần vốn góp cho Chủ sở hữu nếu Công ty đã hoạt động kinh doanh liên tục từ 02 năm trở lên kể từ ngày đăng ký thành lập và bảo đảm thanh toán đủ các khoản nợ, nghĩa vụ tài sản khác sau khi hoàn trả; vốn điều lệ không được Chủ sở hữu thanh toán đầy đủ và đúng hạn.
# Quyền của Chủ sở hữu
1. Quyết định nội dung Điều lệ, sửa đổi, bổ sung Điều lệ; quyết định đầu tư, kinh doanh và quản trị nội bộ Công ty.
2. Chuyển nhượng, tặng cho một phần hoặc toàn bộ vốn điều lệ cho tổ chức, cá nhân khác; quyết định tăng vốn điều lệ; quyết định phát hành trái phiếu.
3. Quyết định việc sử dụng lợi nhuận sau khi đã hoàn thành nghĩa vụ thuế và các nghĩa vụ tài chính khác.
4. Quyết định tổ chức lại, giải thể, yêu cầu phá sản Công ty; thu hồi toàn bộ giá trị tài sản của Công ty sau khi hoàn thành giải thể hoặc phá sản.
5. Các quyền khác theo quy định của Luật Doanh nghiệp.
# Nghĩa vụ của Chủ sở hữu
1. Góp đủ và đúng hạn vốn điều lệ; tuân thủ Điều lệ Công ty.
2. Xác định và tách biệt tài sản của mình với tài sản của Công ty; tách biệt chi tiêu của cá nhân và gia đình mình với chi tiêu của Công ty.
3. Tuân thủ quy định của pháp luật về hợp đồng trong việc mua, bán, vay, cho vay, thuê, cho thuê và giao dịch khác giữa Công ty và Chủ sở hữu.
4. Chỉ được rút vốn bằng cách chuyển nhượng một phần hoặc toàn bộ vốn điều lệ cho tổ chức, cá nhân khác. Trường hợp rút vốn dưới hình thức khác, Chủ sở hữu và cá nhân, tổ chức có liên quan phải liên đới chịu trách nhiệm về các khoản nợ và nghĩa vụ tài sản khác của Công ty.
5. Không được rút lợi nhuận khi Công ty không thanh toán đủ các khoản nợ và nghĩa vụ tài sản khác đến hạn.
## Chương III. Cơ cấu tổ chức quản lý
# Cơ cấu tổ chức
Công ty có Chủ tịch công ty và Giám đốc hoặc Tổng giám đốc. Chủ sở hữu đồng thời là Chủ tịch công ty, có thể kiêm hoặc thuê người khác làm Giám đốc hoặc Tổng giám đốc.
# Chủ tịch công ty
1. Chủ tịch công ty nhân danh Chủ sở hữu thực hiện quyền và nghĩa vụ của Chủ sở hữu; nhân danh Công ty thực hiện quyền và nghĩa vụ của Công ty, trừ quyền và nghĩa vụ của Giám đốc hoặc Tổng giám đốc.
2. Quyết định của Chủ tịch công ty về thực hiện quyền và nghĩa vụ của Chủ sở hữu được lập thành văn bản và có hiệu lực kể từ ngày ký, trừ trường hợp văn bản có quy định khác.
''' + GD % ((CSH,) * 5) + CUOI % ('Lợi nhuận sau khi hoàn thành nghĩa vụ thuế và các nghĩa vụ tài chính khác thuộc quyền quyết định của Chủ sở hữu. Trường hợp kinh doanh thua lỗ, Chủ sở hữu quyết định chuyển lỗ sang các năm sau theo quy định của pháp luật về thuế hoặc dùng quỹ dự phòng để bù đắp.',
    CSH, CSH, 'thuộc về Chủ sở hữu', 'Việc sửa đổi, bổ sung Điều lệ do Chủ sở hữu quyết định bằng văn bản. Điều lệ sửa đổi, bổ sung phải có họ, tên và chữ ký của Chủ sở hữu hoặc người đại diện theo pháp luật.') +
      '@ @CHỦ SỞ HỮU CÔNG TY\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{csh.hoten?}}')

# ---------------- Điều lệ TNHH 2 thành viên trở lên ----------------
HD = 'Hội đồng thành viên'
build('dieu-le-2tv', QH + '''^ĐIỀU LỆ
^{{TEN}}
''' + CANCU + '''Các thành viên có tên tại Điều lệ này cùng thống nhất thành lập {{TEN}} (sau đây gọi là "Công ty") và thông qua Điều lệ với các nội dung sau:
''' + CHUNG % 'Công ty là công ty trách nhiệm hữu hạn hai thành viên trở lên, có từ 02 đến 50 thành viên. Thành viên chịu trách nhiệm về các khoản nợ và nghĩa vụ tài sản khác của Công ty trong phạm vi số vốn đã góp, trừ trường hợp thành viên chưa góp đủ vốn theo quy định của Luật Doanh nghiệp. Công ty không được phát hành cổ phần, trừ trường hợp để chuyển đổi thành công ty cổ phần; được phát hành trái phiếu theo quy định của pháp luật.' + '''## Chương II. Vốn điều lệ và thành viên
# Thông tin thành viên
{{each tv}}
{{.stt}}. Họ và tên: {{.HOTEN}}. Ngày sinh: {{.ns}}. Giới tính: {{.gt}}. Dân tộc: {{.dt2}}. Quốc tịch: {{.qt}}. Số định danh cá nhân: {{.cccd}}. Địa chỉ liên lạc: {{.dcll}}.
{{end}}
# Vốn điều lệ và phần vốn góp
1. Vốn điều lệ của Công ty là {{von}} đồng (bằng chữ: {{von_chu}}).
2. Phần vốn góp, tỷ lệ phần vốn góp của từng thành viên:
| STT | Thành viên | Phần vốn góp (VNĐ) | Tỷ lệ (%) | Loại tài sản
| {{#tv}}{{.stt}} | {{.hoten}} | {{.von}} | {{.tyle}} | {{.taisan}}
3. Thành viên phải góp đủ và đúng loại tài sản đã cam kết khi đăng ký thành lập doanh nghiệp trong thời hạn 90 ngày kể từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp, không kể thời gian vận chuyển, nhập khẩu tài sản góp vốn, thực hiện thủ tục hành chính để chuyển quyền sở hữu tài sản. Trong thời hạn này, thành viên có các quyền và nghĩa vụ tương ứng với tỷ lệ phần vốn góp đã cam kết.
4. Sau thời hạn trên mà thành viên chưa góp vốn thì đương nhiên không còn là thành viên của Công ty; thành viên chưa góp đủ vốn có các quyền tương ứng với phần vốn góp đã góp; phần vốn góp chưa góp được chào bán theo nghị quyết, quyết định của Hội đồng thành viên. Công ty phải đăng ký thay đổi vốn điều lệ, tỷ lệ phần vốn góp trong thời hạn 30 ngày kể từ ngày cuối cùng phải góp đủ vốn.
5. Tại thời điểm góp đủ phần vốn góp, Công ty cấp giấy chứng nhận phần vốn góp cho thành viên tương ứng với giá trị phần vốn đã góp và lập sổ đăng ký thành viên.
# Quyền và nghĩa vụ của thành viên
1. Thành viên có quyền: tham dự họp Hội đồng thành viên, thảo luận, kiến nghị, biểu quyết; có số phiếu biểu quyết tương ứng với phần vốn góp; được chia lợi nhuận tương ứng với phần vốn góp sau khi Công ty đã nộp đủ thuế và hoàn thành các nghĩa vụ tài chính khác; được chia giá trị tài sản còn lại khi Công ty giải thể hoặc phá sản; được ưu tiên góp thêm vốn khi Công ty tăng vốn điều lệ; định đoạt phần vốn góp của mình; tự mình hoặc nhân danh Công ty khởi kiện trách nhiệm dân sự đối với người quản lý theo quy định của Luật Doanh nghiệp.
2. Thành viên, nhóm thành viên sở hữu từ 10% vốn điều lệ trở lên có quyền yêu cầu triệu tập họp Hội đồng thành viên và các quyền khác theo quy định của Luật Doanh nghiệp. Trường hợp Công ty có một thành viên sở hữu trên 90% vốn điều lệ thì nhóm thành viên còn lại đương nhiên có các quyền này.
3. Thành viên có nghĩa vụ: góp đủ, đúng hạn số vốn đã cam kết; không được rút vốn đã góp dưới mọi hình thức, trừ trường hợp Luật Doanh nghiệp cho phép; tuân thủ Điều lệ; chấp hành nghị quyết, quyết định của Hội đồng thành viên.
# Mua lại và chuyển nhượng phần vốn góp
1. Thành viên có quyền yêu cầu Công ty mua lại phần vốn góp của mình nếu đã bỏ phiếu không tán thành nghị quyết, quyết định của Hội đồng thành viên về sửa đổi, bổ sung nội dung Điều lệ liên quan đến quyền và nghĩa vụ của thành viên, Hội đồng thành viên; tổ chức lại Công ty. Yêu cầu phải bằng văn bản và gửi đến Công ty trong thời hạn 15 ngày kể từ ngày thông qua nghị quyết, quyết định. Công ty mua lại theo giá thỏa thuận hoặc giá thị trường trong thời hạn 15 ngày kể từ ngày nhận được yêu cầu.
2. Thành viên muốn chuyển nhượng một phần hoặc toàn bộ phần vốn góp phải chào bán cho các thành viên còn lại theo tỷ lệ tương ứng với phần vốn góp của họ với cùng điều kiện; chỉ được chuyển nhượng cho người không phải là thành viên với cùng điều kiện nếu các thành viên còn lại không mua hoặc không mua hết trong thời hạn 30 ngày kể từ ngày chào bán.
# Tăng, giảm vốn điều lệ
1. Công ty tăng vốn điều lệ bằng cách tăng vốn góp của thành viên hoặc tiếp nhận thêm vốn góp của thành viên mới.
2. Công ty giảm vốn điều lệ trong các trường hợp: hoàn trả một phần vốn góp cho thành viên theo tỷ lệ phần vốn góp nếu Công ty đã hoạt động kinh doanh liên tục từ 02 năm trở lên và bảo đảm thanh toán đủ các khoản nợ, nghĩa vụ tài sản khác sau khi hoàn trả; mua lại phần vốn góp của thành viên; vốn điều lệ không được các thành viên thanh toán đầy đủ và đúng hạn.
## Chương III. Cơ cấu tổ chức quản lý
# Cơ cấu tổ chức
Công ty có Hội đồng thành viên, Chủ tịch Hội đồng thành viên, Giám đốc hoặc Tổng giám đốc.
# Hội đồng thành viên
1. Hội đồng thành viên là cơ quan quyết định cao nhất của Công ty, gồm tất cả thành viên, họp ít nhất mỗi năm một lần.
2. Hội đồng thành viên quyết định: chiến lược phát triển và kế hoạch kinh doanh hằng năm; tăng, giảm vốn điều lệ, thời điểm và phương thức huy động thêm vốn, phát hành trái phiếu; dự án đầu tư phát triển; giải pháp phát triển thị trường; bầu, miễn nhiệm, bãi nhiệm Chủ tịch Hội đồng thành viên; bổ nhiệm, miễn nhiệm, ký và chấm dứt hợp đồng với Giám đốc hoặc Tổng giám đốc, Kế toán trưởng; mức lương, thù lao, thưởng của người quản lý; thông qua báo cáo tài chính, phương án sử dụng và phân chia lợi nhuận hoặc xử lý lỗ; cơ cấu tổ chức quản lý; lập chi nhánh, văn phòng đại diện; sửa đổi, bổ sung Điều lệ; tổ chức lại, giải thể, yêu cầu phá sản Công ty; các vấn đề khác theo quy định của Luật Doanh nghiệp.
# Chủ tịch Hội đồng thành viên
Hội đồng thành viên bầu một thành viên làm Chủ tịch với nhiệm kỳ không quá 05 năm và có thể được bầu lại với số nhiệm kỳ không hạn chế. Chủ tịch Hội đồng thành viên có thể kiêm Giám đốc hoặc Tổng giám đốc; chuẩn bị chương trình, kế hoạch hoạt động, nội dung, tài liệu họp; triệu tập, chủ trì cuộc họp hoặc tổ chức lấy ý kiến thành viên; giám sát việc thực hiện và thay mặt Hội đồng thành viên ký các nghị quyết, quyết định.
# Họp và thông qua nghị quyết, quyết định của Hội đồng thành viên
1. Cuộc họp Hội đồng thành viên được tiến hành khi có số thành viên dự họp sở hữu từ 65% vốn điều lệ trở lên. Trường hợp không đủ điều kiện, cuộc họp lần thứ hai được triệu tập trong thời hạn 15 ngày kể từ ngày dự định họp lần thứ nhất và được tiến hành khi có số thành viên dự họp sở hữu từ 50% vốn điều lệ trở lên; cuộc họp lần thứ ba được triệu tập trong thời hạn 10 ngày kể từ ngày dự định họp lần thứ hai và được tiến hành không phụ thuộc số thành viên dự họp.
2. Nghị quyết, quyết định được thông qua tại cuộc họp khi được số thành viên sở hữu từ 65% tổng số vốn góp của tất cả thành viên dự họp trở lên tán thành; đối với quyết định bán tài sản có giá trị từ 50% tổng giá trị tài sản trở lên ghi trong báo cáo tài chính gần nhất, sửa đổi, bổ sung Điều lệ, tổ chức lại, giải thể Công ty thì phải được số thành viên sở hữu từ 75% tổng số vốn góp của tất cả thành viên dự họp trở lên tán thành.
3. Nghị quyết, quyết định được thông qua dưới hình thức lấy ý kiến bằng văn bản khi được số thành viên sở hữu từ 65% vốn điều lệ trở lên tán thành.
4. Cuộc họp phải được ghi biên bản, thông qua ngay trước khi kết thúc cuộc họp và có chữ ký của chủ tọa, người ghi biên bản.
''' + GD % ((HD,) * 5) + CUOI % ('Công ty chỉ được chia lợi nhuận cho các thành viên khi kinh doanh có lãi, đã hoàn thành nghĩa vụ thuế và các nghĩa vụ tài chính khác, bảo đảm thanh toán đủ các khoản nợ và nghĩa vụ tài sản khác đến hạn sau khi chia lợi nhuận. Lợi nhuận được chia theo tỷ lệ phần vốn góp. Trường hợp kinh doanh thua lỗ, Hội đồng thành viên quyết định chuyển lỗ sang các năm sau theo quy định của pháp luật về thuế hoặc dùng quỹ dự phòng để bù đắp.',
    HD, HD, 'được chia cho các thành viên theo tỷ lệ phần vốn góp', 'Việc sửa đổi, bổ sung Điều lệ do Hội đồng thành viên quyết định theo tỷ lệ biểu quyết quy định tại Điều lệ này. Điều lệ sửa đổi, bổ sung phải có họ, tên và chữ ký của Chủ tịch Hội đồng thành viên hoặc người đại diện theo pháp luật.') + '''^CHỮ KÝ CỦA CÁC THÀNH VIÊN
| STT | Họ và tên | Chữ ký
| {{#tv}}{{.stt}} | {{.hoten}} | {{.trong?}}
@ @NGƯỜI ĐẠI DIỆN THEO PHÁP LUẬT\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{dd.hoten?}}''')

# ---------------- Điều lệ công ty cổ phần ----------------
DH = 'Đại hội đồng cổ đông'
HQ = 'Hội đồng quản trị'
build('dieu-le-cp', QH + '''^ĐIỀU LỆ
^{{TEN}}
''' + CANCU + '''Các cổ đông sáng lập có tên tại Điều lệ này cùng thống nhất thành lập {{TEN}} (sau đây gọi là "Công ty") và thông qua Điều lệ với các nội dung sau:
''' + CHUNG % 'Công ty là công ty cổ phần, có tối thiểu 03 cổ đông và không hạn chế số lượng tối đa. Cổ đông chỉ chịu trách nhiệm về các khoản nợ và nghĩa vụ tài sản khác của Công ty trong phạm vi số vốn đã góp. Công ty có quyền phát hành cổ phần, trái phiếu và các loại chứng khoán khác theo quy định của pháp luật.' + '''## Chương II. Vốn điều lệ, cổ phần và cổ đông
# Cổ đông sáng lập
{{each tv}}
{{.stt}}. Họ và tên: {{.HOTEN}}. Ngày sinh: {{.ns}}. Giới tính: {{.gt}}. Dân tộc: {{.dt2}}. Quốc tịch: {{.qt}}. Số định danh cá nhân: {{.cccd}}. Địa chỉ liên lạc: {{.dcll}}.
{{end}}
# Vốn điều lệ và cổ phần
1. Vốn điều lệ của Công ty là {{von}} đồng (bằng chữ: {{von_chu}}), được chia thành {{socp}} cổ phần phổ thông, mệnh giá {{menhgia}} đồng/cổ phần.
2. Tổng số cổ phần được quyền chào bán khi đăng ký thành lập là {{socp}} cổ phần phổ thông.
3. Số cổ phần của từng cổ đông sáng lập:
| STT | Cổ đông sáng lập | Số cổ phần | Giá trị (VNĐ) | Tỷ lệ (%)
| {{#tv}}{{.stt}} | {{.hoten}} | {{.cp}} | {{.von}} | {{.tyle}}
4. Các cổ đông phải thanh toán đủ số cổ phần đã đăng ký mua trong thời hạn 90 ngày kể từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp, không kể thời gian vận chuyển, nhập khẩu tài sản góp vốn, thực hiện thủ tục hành chính để chuyển quyền sở hữu tài sản.
5. Sau thời hạn trên, cổ đông chưa thanh toán số cổ phần đã đăng ký mua đương nhiên không còn là cổ đông; cổ đông chỉ thanh toán một phần có quyền tương ứng với số cổ phần đã thanh toán. Trong thời hạn 30 ngày kể từ ngày kết thúc thời hạn phải thanh toán đủ, Công ty phải đăng ký điều chỉnh vốn điều lệ bằng giá trị mệnh giá số cổ phần đã được thanh toán đủ, trừ trường hợp số cổ phần chưa thanh toán đã được bán hết, và đăng ký thay đổi cổ đông sáng lập.
# Cổ phiếu, sổ đăng ký cổ đông
Công ty phát hành cổ phiếu và lập, lưu giữ sổ đăng ký cổ đông từ khi được cấp Giấy chứng nhận đăng ký doanh nghiệp. Sổ đăng ký cổ đông có các nội dung chủ yếu theo quy định của Luật Doanh nghiệp và được lưu giữ tại trụ sở chính.
# Quyền và nghĩa vụ của cổ đông phổ thông
1. Cổ đông phổ thông có quyền: tham dự, phát biểu trong cuộc họp Đại hội đồng cổ đông và biểu quyết, mỗi cổ phần phổ thông có một phiếu biểu quyết; nhận cổ tức theo quyết định của Đại hội đồng cổ đông; ưu tiên mua cổ phần mới tương ứng với tỷ lệ sở hữu; tự do chuyển nhượng cổ phần, trừ trường hợp bị hạn chế theo Luật Doanh nghiệp và Điều lệ này; xem xét, tra cứu thông tin theo quy định; nhận một phần tài sản còn lại tương ứng với tỷ lệ sở hữu cổ phần khi Công ty giải thể hoặc phá sản.
2. Cổ đông hoặc nhóm cổ đông sở hữu từ 05% tổng số cổ phần phổ thông trở lên có các quyền xem xét, tra cứu sổ biên bản, yêu cầu triệu tập họp Đại hội đồng cổ đông; cổ đông hoặc nhóm cổ đông sở hữu từ 10% tổng số cổ phần phổ thông trở lên có quyền đề cử người vào Hội đồng quản trị, Ban kiểm soát theo quy định của Luật Doanh nghiệp.
3. Cổ đông phổ thông có nghĩa vụ: thanh toán đủ, đúng hạn số cổ phần cam kết mua; không được rút vốn đã góp ra khỏi Công ty dưới mọi hình thức, trừ trường hợp được Công ty hoặc người khác mua lại cổ phần; tuân thủ Điều lệ và quy chế quản lý nội bộ; chấp hành nghị quyết, quyết định của Đại hội đồng cổ đông, Hội đồng quản trị; bảo mật thông tin do Công ty cung cấp.
# Chuyển nhượng cổ phần
1. Cổ phần được tự do chuyển nhượng, trừ trường hợp quy định tại khoản 2 Điều này.
2. Trong thời hạn 03 năm kể từ ngày Công ty được cấp Giấy chứng nhận đăng ký doanh nghiệp, cổ phần phổ thông của cổ đông sáng lập được tự do chuyển nhượng cho cổ đông sáng lập khác và chỉ được chuyển nhượng cho người không phải là cổ đông sáng lập nếu được sự chấp thuận của Đại hội đồng cổ đông.
# Mua lại cổ phần
1. Cổ đông đã biểu quyết không thông qua nghị quyết về việc tổ chức lại Công ty hoặc thay đổi quyền, nghĩa vụ của cổ đông quy định tại Điều lệ có quyền yêu cầu Công ty mua lại cổ phần của mình bằng văn bản trong thời hạn 10 ngày kể từ ngày Đại hội đồng cổ đông thông qua nghị quyết. Công ty phải mua lại với giá thị trường trong thời hạn 90 ngày kể từ ngày nhận được yêu cầu.
2. Công ty có quyền mua lại không quá 30% tổng số cổ phần phổ thông đã bán theo quyết định của Hội đồng quản trị (không quá 10% tổng số cổ phần của từng loại đã bán trong 12 tháng) hoặc của Đại hội đồng cổ đông trong các trường hợp khác.
# Tăng, giảm vốn điều lệ
Việc tăng vốn điều lệ thông qua chào bán cổ phần và giảm vốn điều lệ do Đại hội đồng cổ đông quyết định, thực hiện theo quy định của Luật Doanh nghiệp.
## Chương III. Cơ cấu tổ chức quản lý
# Cơ cấu tổ chức
1. Công ty có Đại hội đồng cổ đông, Hội đồng quản trị và Giám đốc hoặc Tổng giám đốc.
2. Công ty có Ban kiểm soát khi có từ 11 cổ đông trở lên hoặc có cổ đông là tổ chức sở hữu từ 50% tổng số cổ phần trở lên. Khi đó Ban kiểm soát có từ 03 đến 05 Kiểm soát viên, nhiệm kỳ không quá 05 năm, thực hiện quyền và nghĩa vụ theo Luật Doanh nghiệp.
# Đại hội đồng cổ đông
1. Đại hội đồng cổ đông gồm tất cả cổ đông có quyền biểu quyết, là cơ quan quyết định cao nhất của Công ty, họp thường niên mỗi năm một lần trong thời hạn 04 tháng kể từ ngày kết thúc năm tài chính; Hội đồng quản trị có thể quyết định gia hạn nhưng không quá 06 tháng.
2. Đại hội đồng cổ đông có quyền: thông qua định hướng phát triển; quyết định loại cổ phần và tổng số cổ phần được quyền chào bán, mức cổ tức hằng năm; bầu, miễn nhiệm, bãi nhiệm thành viên Hội đồng quản trị, Kiểm soát viên; quyết định đầu tư hoặc bán tài sản có giá trị từ 35% tổng giá trị tài sản trở lên ghi trong báo cáo tài chính gần nhất; sửa đổi, bổ sung Điều lệ; thông qua báo cáo tài chính hằng năm; quyết định mua lại trên 10% tổng số cổ phần đã bán của mỗi loại; quyết định tổ chức lại, giải thể Công ty; các quyền khác theo Luật Doanh nghiệp.
# Họp và thông qua nghị quyết của Đại hội đồng cổ đông
1. Cuộc họp được tiến hành khi có số cổ đông dự họp đại diện trên 50% tổng số phiếu biểu quyết. Trường hợp không đủ điều kiện, cuộc họp lần thứ hai được mời trong thời hạn 30 ngày kể từ ngày dự định họp lần thứ nhất và được tiến hành khi có số cổ đông dự họp đại diện từ 33% tổng số phiếu biểu quyết trở lên; cuộc họp lần thứ ba được mời trong thời hạn 20 ngày kể từ ngày dự định họp lần thứ hai và được tiến hành không phụ thuộc tổng số phiếu biểu quyết của cổ đông dự họp.
2. Nghị quyết về loại cổ phần và tổng số cổ phần của từng loại, thay đổi ngành, nghề và lĩnh vực kinh doanh, thay đổi cơ cấu tổ chức quản lý, dự án đầu tư hoặc bán tài sản có giá trị từ 35% tổng giá trị tài sản trở lên, tổ chức lại, giải thể Công ty được thông qua nếu được số cổ đông đại diện từ 65% tổng số phiếu biểu quyết trở lên của tất cả cổ đông dự họp tán thành.
3. Các nghị quyết khác được thông qua khi được số cổ đông sở hữu trên 50% tổng số phiếu biểu quyết của tất cả cổ đông dự họp tán thành. Việc bầu thành viên Hội đồng quản trị, Kiểm soát viên thực hiện theo phương thức bầu dồn phiếu.
4. Trường hợp lấy ý kiến bằng văn bản, nghị quyết được thông qua nếu được số cổ đông sở hữu trên 50% tổng số phiếu biểu quyết của tất cả cổ đông có quyền biểu quyết tán thành.
# Hội đồng quản trị
1. Hội đồng quản trị là cơ quan quản lý Công ty, có toàn quyền nhân danh Công ty để quyết định, thực hiện quyền và nghĩa vụ của Công ty, trừ các quyền và nghĩa vụ thuộc thẩm quyền của Đại hội đồng cổ đông.
2. Hội đồng quản trị có 03 thành viên, nhiệm kỳ không quá 05 năm và có thể được bầu lại với số nhiệm kỳ không hạn chế. Hội đồng quản trị bầu, miễn nhiệm, bãi nhiệm Chủ tịch trong số các thành viên. Chủ tịch Hội đồng quản trị có thể kiêm Giám đốc hoặc Tổng giám đốc.
3. Hội đồng quản trị họp ít nhất mỗi quý một lần; cuộc họp được tiến hành khi có từ ba phần tư tổng số thành viên trở lên dự họp. Nghị quyết, quyết định được thông qua nếu được đa số thành viên dự họp tán thành; trường hợp số phiếu ngang nhau thì quyết định cuối cùng thuộc về phía có ý kiến của Chủ tịch Hội đồng quản trị.
''' + GD % ((HQ,) * 5) + CUOI % ('Cổ tức trả cho cổ phần phổ thông được xác định căn cứ vào số lợi nhuận ròng đã thực hiện. Công ty chỉ được trả cổ tức khi đã hoàn thành nghĩa vụ thuế và các nghĩa vụ tài chính khác, đã trích lập các quỹ và bù đắp đủ lỗ trước đó, và ngay sau khi trả hết số cổ tức vẫn bảo đảm thanh toán đủ các khoản nợ, nghĩa vụ tài sản khác đến hạn. Cổ tức được thanh toán đầy đủ trong thời hạn 06 tháng kể từ ngày kết thúc họp Đại hội đồng cổ đông thường niên. Việc xử lý lỗ do Đại hội đồng cổ đông quyết định.',
    DH, DH, 'được chia cho các cổ đông theo tỷ lệ sở hữu cổ phần', 'Việc sửa đổi, bổ sung Điều lệ do Đại hội đồng cổ đông quyết định theo tỷ lệ biểu quyết quy định tại Điều lệ này. Điều lệ sửa đổi, bổ sung phải có họ, tên và chữ ký của người đại diện theo pháp luật.') + '''^CHỮ KÝ CỦA CÁC CỔ ĐÔNG SÁNG LẬP
| STT | Họ và tên | Chữ ký
| {{#tv}}{{.stt}} | {{.hoten}} | {{.trong?}}
@ @NGƯỜI ĐẠI DIỆN THEO PHÁP LUẬT\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{dd.hoten?}}''')

# ---------------- Uỷ quyền ----------------
build('uy-quyen', QH + NGAY + '''^VĂN BẢN ỦY QUYỀN
~(Về việc thực hiện {{uq.viec}})
*1. Bên ủy quyền
Họ và tên: {{dd.HOTEN}}
Ngày sinh: {{dd.ns}}    Số định danh cá nhân: {{dd.cccd}}
Địa chỉ liên lạc: {{dd.dcll}}
Điện thoại: {{dd.dt}}
Là {{uq.tucach}}
*2. Bên được ủy quyền
Họ và tên: {{uq.HOTEN}}
Ngày sinh: {{uq.ns}}    Số định danh cá nhân: {{uq.cccd}}
Địa chỉ liên lạc: {{uq.dcll}}
Điện thoại: {{uq.dt}}    Thư điện tử: {{uq.email}}
*3. Nội dung ủy quyền
Bên ủy quyền ủy quyền cho Bên được ủy quyền thay mặt mình thực hiện các công việc sau:
a) Nộp hồ sơ {{uq.viec}} tại {{noinhan}}, trực tiếp hoặc qua mạng thông tin điện tử; nộp phí, lệ phí theo quy định;
b) Nhận thông báo, bổ sung, giải trình, chỉnh sửa hồ sơ theo yêu cầu của cơ quan đăng ký kinh doanh;
c) Nhận kết quả giải quyết thủ tục.
*4. Thời hạn và cam kết
Văn bản này có hiệu lực kể từ ngày ký đến khi Bên được ủy quyền hoàn thành công việc nêu trên hoặc khi Bên ủy quyền có văn bản chấm dứt. Bên được ủy quyền không được ủy quyền lại cho người khác.
Hai bên cam kết thông tin nêu trên là đúng sự thật và chịu trách nhiệm trước pháp luật về nội dung ủy quyền.
@BÊN ĐƯỢC ỦY QUYỀN\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{uq.hoten?}}@BÊN ỦY QUYỀN\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{dd.hoten?}}''')

# ---------------- Quyết định / nghị quyết và biên bản ----------------
DAU = '''@{{TEN}}\\n———————\\nSố: {{so_qd}}@CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\\nĐộc lập - Tự do - Hạnh phúc\\n———————
'''
build('quyet-dinh', DAU + NGAY + '''^{{qd.loai}}
^{{qd.vv}}
^{{qd.coquan}}
''' + CANCU + '''Căn cứ Điều lệ {{TEN}};
{{if qd.bienban}}
Căn cứ Biên bản họp {{qd.hop}} ngày {{nk.full}};
{{end}}
^{{qd.dong}}
{{each qd.dieu}}
*Điều {{.stt}}. {{.td}}
{{.nd}}
{{end}}
@Nơi nhận:\\n- Như trên;\\n- Lưu: Văn thư.@{{qd.nguoiky}}\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{qd.ten?}}''')

build('bien-ban-hop', DAU + NGAY + '''^BIÊN BẢN HỌP {{qd.HOP}}
^{{qd.vv}}
Hôm nay, ngày {{nk.full}}, tại trụ sở {{TEN}}, mã số doanh nghiệp {{mst}}, địa chỉ: {{ts.full}}, {{qd.hop}} tiến hành họp.
*I. Thành phần tham dự
Chủ tọa: {{hop.chutoa}}
Người ghi biên bản: {{hop.thuky}}
| STT | Họ và tên | {{hop.cotvon}} | Tỷ lệ (%)
| {{#hop.ds}}{{.stt}} | {{.hoten}} | {{.von}} | {{.tyle}}
{{hop.nguoi}} dự họp đại diện cho 100% {{hop.donvi}}. Cuộc họp đủ điều kiện tiến hành theo Luật Doanh nghiệp và Điều lệ Công ty.
*II. Nội dung họp
Chủ tọa trình bày và cuộc họp thảo luận các nội dung sau:
{{each qd.nd_hop}}
{{.stt}}. {{.td}}
{{.nd}}
{{end}}
*III. Biểu quyết
Tán thành: 100% {{hop.donvi}} dự họp. Không tán thành: 0%. Không có ý kiến: 0%.
*IV. Kết luận
Cuộc họp thống nhất thông qua toàn bộ nội dung nêu tại Mục II và giao người đại diện theo pháp luật thực hiện thủ tục với cơ quan có thẩm quyền.
Biên bản được đọc lại cho mọi người dự họp cùng nghe, thống nhất thông qua và ký tên. Cuộc họp kết thúc cùng ngày.
@NGƯỜI GHI BIÊN BẢN\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{hop.thuky?}}@CHỦ TỌA\\n(Ký và ghi họ tên)\\n \\n \\n \\n{{hop.chutoa?}}''')
print('OK')
