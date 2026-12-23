#!/usr/bin/env python3
"""Gắn trường {{...}} vào mẫu Word gốc của Cổng thông tin quốc gia về ĐKDN.

Chạy:  python3 gan_truong.py     (cần: pip install lxml)
Vào:   mau-goc/*.docx  (tải nguyên bản từ dangkykinhdoanh.gov.vn)
Ra:    wp-content/themes/flatsome-dichvu/assets/ho-so/*.docx

Cú pháp trường: xem README.md cùng thư mục. Khi Nhà nước đổi mẫu: thay file trong mau-goc,
chạy lại; nhãn nào không còn khớp thì script báo lỗi ngay (không sinh file sai).
"""
import copy
import os
import re
import unicodedata
import zipfile

from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../wp-content/themes/flatsome-dichvu/assets/ho-so')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML = '{http://www.w3.org/XML/1998/namespace}'
D = r'[\s.…]'           # ký tự chấm điền / khoảng trắng / tab


def q(t):
    return '{%s}%s' % (W, t)


class Tpl:
    def __init__(self, name):
        self.name = name
        self.zip = zipfile.ZipFile(os.path.join(HERE, 'mau-goc', name + '.docx'))
        self.root = etree.fromstring(self.zip.read('word/document.xml'))
        for x in self.root.iter(q('t')):      # mẫu gốc lẫn chữ tổ hợp / dựng sẵn
            x.text = unicodedata.normalize('NFC', x.text or '')
        self.body = self.root.find(q('body'))
        self.p = list(self.root.iter(q('p')))
        self.i = 0          # con trỏ: find() luôn tìm từ đây trở đi

    # --- đọc ---
    def chars(self, p):
        out = []
        for r in p.iter(q('r')):
            if next((a for a in r.iterancestors(q('p'))), None) is not p:
                continue
            for x in r:
                if x.tag == q('t'):
                    out += [(c, x) for c in (x.text or '')]
                elif x.tag == q('tab'):
                    out.append(('\t', x))
                elif x.tag == q('br') and x.get(q('type')) is None:
                    out.append(('\n', x))
        return out

    def text(self, p):
        return ''.join(c for c, _ in self.chars(p))

    def find(self, prefix, start=None, move=True):
        for i in range(self.i if start is None else start, len(self.p)):
            if self.p[i].getroottree().getroot() is self.root and self.text(self.p[i]).strip().startswith(prefix):
                if move:
                    self.i = i + 1
                return i
        raise SystemExit('%s: không thấy "%s" (từ đoạn %d)' % (self.name, prefix, self.i))

    # --- sửa ---
    def sub(self, i, rx, repl):
        """Thay đoạn khớp rx trong 1 đoạn văn, giữ định dạng của ký tự đầu tiên bị thay."""
        p = self.p[i]
        ch = self.chars(p)
        s = ''.join(c for c, _ in ch)
        m = re.search(rx, s)
        if not m:
            raise SystemExit('%s đoạn %d: "%s" không khớp %s' % (self.name, i, s, rx))
        new = m.expand(repl)
        a, b = m.span()
        k = 0               # giữ nguyên phần đầu giống nhau
        while k < len(new) and a + k < b and new[k] == s[a + k]:
            k += 1
        a, new = a + k, new[k:]
        host = ch[a - 1][1] if a and ch[a - 1][1].tag == q('t') else ch[a][1]
        buf = {}
        for n, (c, x) in enumerate(ch):
            if x.tag == q('t'):
                buf.setdefault(x, [])
                if not a <= n < b:
                    buf[x].append(c)
                if n == a - 1 and x is host:
                    buf[x].append(new)
            elif a <= n < b and x is not host:
                x.getparent().remove(x)
        if host.tag != q('t'):
            t = etree.Element(q('t'))
            t.text = new
            host.getparent().replace(host, t)
            t.set(XML + 'space', 'preserve')
        elif not (a and ch[a - 1][1] is host):
            buf[host].insert(0, new)
        for x, v in buf.items():
            x.text = ''.join(v)
            x.set(XML + 'space', 'preserve')

    def run(self, text, like=None, size=None):
        r = etree.Element(q('r'))
        src = like.find('.//' + q('rPr')) if like is not None else None
        pr = etree.SubElement(r, q('rPr'))
        if src is not None:
            for c in src:
                if c.tag in (q('rFonts'), q('b'), q('sz'), q('szCs')):
                    pr.append(copy.deepcopy(c))
        if size:
            for t in ('sz', 'szCs'):
                for o in pr.findall(q(t)):
                    pr.remove(o)
                etree.SubElement(pr, q(t)).set(q('val'), str(size))
        t = etree.SubElement(r, q('t'))
        t.text = text
        t.set(XML + 'space', 'preserve')
        return r

    def put(self, i, text, start=False, size=None):
        """Thêm chữ vào cuối (hoặc đầu) đoạn – dùng cho ô bảng trống."""
        p = self.p[i]
        r = self.run(text, p, size)
        ppr = p.find(q('pPr'))
        if start:
            p.insert(1 if ppr is not None else 0, r)
        else:
            p.append(r)

    def noshape(self, i):
        """Bỏ ô vuông vẽ nổi (hình chữ nhật) trong đoạn – thay bằng ký tự ☐/☒ nằm trong dòng."""
        n = 0
        for x in list(self.p[i].iter('{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent')):
            g = x.find('.//{*}prstGeom')
            if g is not None and g.get('prst') == 'rect':
                x.getparent().remove(x)
                n += 1
        if not n:
            raise SystemExit('%s đoạn %d: không có ô vuông' % (self.name, i))

    def box(self, i, tag, start=False):
        self.noshape(i)
        self.put(i, ('{{x:%s}} ' if start else ' {{x:%s}}') % tag if self.text(self.p[i]).strip() else '{{x:%s}}' % tag, start)

    def box_after(self, label, tag):
        """Ô vuông ở ô bảng ngay sau nhãn."""
        i = self.find(label)
        for k in range(i + 1, i + 4):
            if self.p[k].find('.//{*}prstGeom') is not None:
                return self.box(k, tag)
        raise SystemExit('%s: không có ô vuông sau "%s"' % (self.name, label))

    def rm(self, a, b):
        """Xoá khối cấp thân văn bản chứa đoạn a..b (kể cả bảng)."""
        for i in range(a, b + 1):
            e = self.p[i]
            while e is not None and e.getparent() is not self.body:
                e = e.getparent()
            if e is not None:
                self.body.remove(e)

    def wrap(self, a, b, cond):
        """Chỉ giữ đoạn a..b khi điều kiện đúng: {{if x}} … {{end}}."""
        def top(i):
            e = self.p[i]
            while e.getparent() is not self.body:
                e = e.getparent()
            return e

        def mark(t):
            p = etree.Element(q('p'))
            p.append(self.run(t))
            return p
        top(a).addprevious(mark('{{if %s}}' % cond))
        top(b).addnext(mark('{{end}}'))

    def row(self, i, lst, tags, size=None):
        """Hàng mẫu của bảng: lặp theo danh sách. size (nửa điểm): bảng nhiều cột hẹp thì chữ nhỏ, không đậm."""
        for k, t in enumerate(['{{#%s}}' % lst + tags[0]] + tags[1:]):
            ind = self.p[i + k].find(q('pPr') + '/' + q('ind'))
            if ind is not None:       # ô hẹp: bỏ thụt đầu dòng
                ind.getparent().remove(ind)
            jc = self.p[i + k].find(q('pPr') + '/' + q('jc'))
            if jc is not None and jc.get(q('val')) == 'both':
                jc.set(q('val'), 'left')
            if t:
                self.put(i + k, t, size=size)
                if size:
                    pr = self.p[i + k].findall(q('r'))[-1].find(q('rPr'))
                    for b in pr.findall(q('b')):
                        pr.remove(b)

    def sign(self, i, tag, dx=4):
        """Ghi sẵn họ tên người ký dưới dòng (Ký và ghi họ tên)."""
        prev = self.p[i]
        for k in range(dx + 1):
            n = etree.Element(q('p'))
            ppr = self.p[i].find(q('pPr'))
            if ppr is not None:
                n.append(copy.deepcopy(ppr))
            if k == dx:
                r = self.run('{{%s?}}' % tag, self.p[i])
                if r.find(q('rPr')).find(q('b')) is None:
                    r.find(q('rPr')).insert(0, etree.Element(q('b')))
                n.append(r)
            prev.addnext(n)
            prev = n

    def save(self, out):
        for x in list(self.root.iter(q('lastRenderedPageBreak'), q('proofErr'))):
            x.getparent().remove(x)
        while True:                      # đoạn trống cuối văn bản đẻ ra trang trắng
            e = [x for x in self.body if x.tag != q('sectPr')][-1]
            if e.tag != q('p') or self.text(e).strip() or e.find('.//' + q('sectPr')) is not None:
                break
            self.body.remove(e)
        for x in self.root.iter():       # mã phiên sửa của Word: không cần, bỏ cho nhẹ
            if isinstance(x.tag, str):
                for a in [a for a in x.attrib if a.startswith('{%s}rsid' % W)]:
                    del x.attrib[a]
        os.makedirs(OUT, exist_ok=True)
        with zipfile.ZipFile(os.path.join(OUT, out + '.docx'), 'w', zipfile.ZIP_DEFLATED) as z:
            for n in self.zip.namelist():
                b = self.zip.read(n)
                if n == 'word/document.xml':
                    b = etree.tostring(self.root, xml_declaration=True, encoding='UTF-8', standalone=True)
                z.writestr(n, b)


# ---------- các khối dùng chung ----------
DATE = r'ngày[\s….]*tháng[\s….]*năm[ \t\u00a0….]*'      # không nuốt dấu xuống dòng sau năm


def head(t, noinhan='{{noinhan}}'):
    i = t.find('……, ngày')
    t.sub(i, r'^…+, ' + DATE, '{{noi_ky}}, ngày {{nk.d}} tháng {{nk.m}} năm {{nk.y}}')
    i = t.find('Kính gửi')
    t.sub(i, r': \(Cơ quan.*$', ': ' + noinhan)


def addr(t, k, full=False):
    i = t.find('Số nhà/phòng')
    t.sub(i, r'thôn:' + D + '*$', 'thôn: {{%s.sn}}' % k)
    i = t.find('Xã/Phường')
    t.sub(i, r'khu:' + D + '*$', 'khu: {{%s.xa}}' % k)
    i = t.find('Tỉnh/Thành phố')
    t.sub(i, r'ương:' + D + '*$', 'ương: {{%s.tinh}}' % k)
    if full:
        i = t.find('Quốc gia')
        t.sub(i, r':' + D + '*$', ': {{%s.qg}}' % k)


def phone_mail(t, k):
    i = t.find('Điện thoại')
    t.sub(i, r':[\s.…]*Thư điện tử', ': {{%s.dt}}    Thư điện tử' % k)
    t.sub(i, r'(Thư điện tử[^:]*):' + D + '*$', r'\1: {{%s.email}}' % k)


def ident(t, k, label):
    i = t.find(label)
    t.sub(i, r':' + D + '*$', ': {{%s.HOTEN}}' % k)
    i = t.find('Sinh ngày' if t.name == 'hkd1' else 'Ngày, tháng, năm sinh')
    t.sub(i, r':[\s.…/]*$', ': {{%s.ns}}' % k)
    i = t.find('Giới tính')
    t.sub(i, r':' + D + '*$', ': {{%s.gt}}' % k)
    i = t.find('Số định danh cá nhân')
    t.sub(i, r':' + D + '*$', ': {{%s.cccd}}' % k)


def person(t, k, label, title=False):
    ident(t, k, label)
    if title:
        i = t.find('Chức danh')
        t.sub(i, r':' + D + '*$', ': {{%s.cd}}' % k)
    addr(t, k + '.dc', True)
    phone_mail(t, k)
    i = t.find('Dân tộc')
    t.sub(i, r'Dân tộc:.*$', 'Dân tộc: {{%s.dt2}}    Quốc tịch: {{%s.qt}}' % (k, k))
    addr(t, k + '.tt', True)


def two(t, label, a, b):
    """Dòng 2 ý: 'Điện thoại: ⇥Số fax (nếu có): ⇥'."""
    i = t.find(label)
    t.sub(i, r'^([^\t]*?:) ?\t', r'\1 {{%s~}}\t' % a)
    t.sub(i, r':' + D + '*$', ': {{%s~}}' % b)
    return i


def zones(t):
    for lab, k in (('Khu công nghiệp', 'kcn'), ('Khu chế xuất', 'kcx'), ('Khu kinh tế', 'kkt'), ('Khu công nghệ cao', 'cnc')):
        t.box_after(lab, 'khu.' + k)


def enterprise(name, out, kind):
    t = Tpl(name)
    head(t)
    person(t, 'dd', 'Tôi là')
    t.box_after('Thành lập mới', '1')
    for lab in ('Thành lập trên cơ sở tách', 'Thành lập trên cơ sở chia', 'Thành lập trên cơ sở hợp', 'Thành lập trên cơ sở chuyển đổi loại',
                'Thành lập trên cơ sở chuyển đổi từ hộ', 'Thành lập trên cơ sở chuyển đổi từ cơ sở'):
        t.box_after(lab, '0')
    for lab, k in (('Tên công ty viết bằng tiếng Việt', 'TEN'), ('Tên công ty viết bằng tiếng nước', 'ten_nn'), ('Tên công ty viết tắt', 'ten_vt')):
        i = t.find(lab)
        t.sub(i, r':' + D + '*$', ': {{%s}}' % k)
    addr(t, 'ts')
    two(t, 'Điện thoại', 'ts.dt', 'ts.fax')
    two(t, 'Thư điện tử', 'ts.email', 'ts.web')
    zones(t)
    i = t.find('- Doanh nghiệp có Giấy chứng nhận quyền sử dụng đất')
    t.noshape(i)
    if kind == '1tv':
        i = t.find('Có  ')
    t.sub(i, r'Có\s+Không\s*$', 'Có {{x:datbien.co}}  Không {{x:datbien.khong}}')
    # Ngành nghề
    i = t.find('4. Ngành, nghề')
    i = t.find('Ngành, nghề kinh doanh chính (đánh dấu')
    t.row(i + 1, 'nganh', ['{{.stt}}', '{{.ten}}', '{{.ma}}', '{{.chinh?}}'])
    if kind == '1tv':
        person(t, 'csh', 'Họ, chữ đệm và tên chủ sở hữu')
        t.box_after('Hội đồng thành viên, Giám đốc', '0')
        t.box_after('Chủ tịch công ty, Giám đốc', '1')
    i = t.find('Vốn điều lệ (bằng số')
    t.sub(i, r':' + D + '*$', ': {{von}} VNĐ')
    i = t.find('Vốn điều lệ (bằng chữ')
    t.sub(i, r':' + D + '*$', ': {{von_chu}}')
    i = t.find('Có hiển thị')
    if kind == '1tv':
        t.noshape(i)
        t.noshape(t.find('Loại nguồn vốn', move=False))
        i = t.find('Có  ')
    else:
        t.noshape(i)
    t.sub(i, r'Có\s+Không\s*$', 'Có {{x:0}}          Không {{x:0}}')
    funding(t)
    if kind == 'cp':
        i = t.find('Mệnh giá')
        t.sub(i, r':' + D + '*$', ': {{menhgia}}')
        i = t.find('Cổ phần phổ thông')
        for k, v in enumerate(('{{socp}}', '{{von}}', '100'), 1):
            t.put(i + k, v, size=20)
        i = t.find('Tổng số')
        for k, v in enumerate(('{{socp}}', '{{von}}', '100'), 1):
            t.put(i + k, v, size=20)
        i = t.find('Thông tin về cổ phần được quyền')
        for lab in ('Cổ phần phổ thông', 'Tổng số'):
            i = t.find(lab)
            t.put(i + 1, '{{socp}}')
    else:
        if kind == '1tv':
            assets(t)
    t.find({'1tv': '9. Người đại diện', '2tv': '8. Người đại diện', 'cp': '10. Người đại diện'}[kind])
    person(t, 'dd', 'Họ, chữ đệm và tên', True)
    tax(t)
    # BHXH
    i = t.find('Phương thức đóng')
    if kind == '2tv':
        t.noshape(i)
    a = [t.find(x) for x in ('Hàng tháng', '03 tháng', '06 tháng')]
    if kind == '1tv':
        for x in a:
            t.noshape(x)
    elif kind == 'cp':
        t.noshape(a[2])
    for x, k in zip(a, ('1', '3', '6')):
        t.put(x, '{{x:bhxh.%s}} ' % k, True)
    # Nội dung chỉ dành cho nhà đầu tư nước ngoài: bỏ câu gửi kèm + phụ lục cam kết
    i = t.find('Xin gửi kèm cam kết của nhà đầu tư nước ngoài')
    t.rm(i, i)
    i = t.find('(Ký và ghi họ tên)')
    t.sign(i, 'dd.hoten')
    a = t.find('Phụ lục')
    b = len(t.p) - 1
    while not t.text(t.p[a - 1]).strip() and t.p[a - 1].getparent() is t.body:
        a -= 1
    for k in range(a, b + 1):
        assert t.p[k].find('.//' + q('sectPr')) is None or k > a
    t.rm(a, b)
    t.save(out)


def funding(t, k=''):
    i = t.find('Vốn tư nhân')
    t.put(i + 1, '{{von}}')
    t.put(i + 2, '100')
    i = t.find('Tổng cộng')
    t.put(i + 1, '{{von}}')
    t.put(i + 2, '100')


def assets(t):
    i = t.find('Đồng Việt Nam')
    t.put(i + 1, '{{von}}')
    t.put(i + 2, '100')
    i = t.find('Tổng số')
    t.put(i + 1, '{{von}}')
    t.put(i + 2, '100')


def tax(t):
    for lab, k in (('Họ, chữ đệm và tên Giám đốc', 'gd'), ('Họ, chữ đệm và tên Kế toán', 'kt')):
        ident(t, k, lab)
        i = t.find('Điện thoại')
        t.sub(i, r':' + D + '*$', ': {{%s.dt}}' % k)
    t.box_after('Hạch toán độc lập', '1')
    t.box(t.find('Có báo cáo tài chính hợp nhất'), '0')
    t.box_after('Hạch toán phụ thuộc', '0')
    i = t.find('Áp dụng từ ngày')
    t.sub(i, r'ngày [\s.…/]*đến ngày [.…/]+', 'ngày 01/01 đến ngày 31/12')
    i = t.find('Tổng số lao động')
    t.sub(i, r':' + D + '*$', ': {{laodong}}')
    t.box(t.find('Có'), '0')
    t.box(t.find('Không'), '1')
    for lab, k in (('Khấu trừ', 'kt'), ('Trực tiếp trên GTGT', 'gt'), ('Trực tiếp trên doanh số', 'ds'), ('Không phải nộp', 'kn')):
        t.box_after(lab, 'vat.' + k)


# ---------- từng mẫu ----------
enterprise('m02', 'mau-02', '1tv')
enterprise('m03', 'mau-03', '2tv')
enterprise('m04', 'mau-04', 'cp')

SIGN_DATE = '{{noi_ky}}, ngày {{nk.d}} tháng {{nk.m}} năm {{nk.y}}'

t = Tpl('m06')
t.row(43, 'tv', ['{{.stt}}', '{{.hoten}}', '{{.ns}}', '{{.gt}}', '{{.giayto}}', '{{.qt}}', '{{.dt2}}', '{{.dcll}}', '{{.von}}', '{{.tyle}}', '{{.taisan}}', '{{.han?}}', '', ''], 18)
i = t.find('……, ngày')
t.sub(i, r'^…+, ' + DATE, SIGN_DATE)
t.sign(i, 'dd.hoten')
t.save('mau-06')

t = Tpl('m07')
t.row(85, 'tv', ['{{.stt}}', '{{.hoten}}', '{{.ns}}', '{{.gt}}', '{{.giayto}}', '{{.qt}}', '{{.dt2}}', '{{.dcll}}', '{{.cp}}', '{{.von}}', '{{.tyle}}',
                 '{{.cp}}', '{{.von}}', '', '', '{{.taisan}}', '{{.han?}}', '', ''], 14)
i = t.find('……, ngày')
t.sub(i, r'^…+, ' + DATE, SIGN_DATE)
t.sign(i, 'dd.hoten')
t.save('mau-07')

t = Tpl('m10')
t.row(71, 'hl', ['{{.stt}}', '{{.hoten}}', '{{.ns}}', '{{.gt}}', '{{.giayto}}', '{{.qt}}', '{{.dt2}}', '{{.dcll}}', '{{.v?}}', '', '{{.v?}}', '{{.b?}}', '', '{{.b?}}',
                 '', '', '', '{{.ql?}}'], 14)
i = t.find('……, ngày')
t.sub(i, r'^…+, ' + DATE, SIGN_DATE)
t.sign(t.find('(Ký và'), 'dd.hoten')
t.save('mau-10')


def notice(name):
    """Phần đầu thông báo của doanh nghiệp đã thành lập."""
    t = Tpl(name)
    t.sub(t.find('TÊN DOANH NGHIỆP'), r'^.*$', '{{TEN}}')
    t.sub(t.find('Số:'), r':.*$', ': {{so_vb}}')
    head(t)
    t.sub(t.find('Tên doanh nghiệp (ghi'), r':' + D + '*$', ': {{TEN}}')
    t.sub(t.find('Mã số doanh nghiệp'), r':' + D + '*$', ': {{mst}}')
    return t


t = notice('m12')
t.noshape(14)
t.put(16, '{{x:0}}')
t.put(18, '{{x:0}}')
t.noshape(23)
t.sub(23, r'Có\s+Không\s*$', 'Có {{x:datbien.co}}  Không {{x:datbien.khong}}')
t.i = 28
t.sub(t.find('Tên doanh nghiệp viết bằng tiếng Việt'), r':' + D + '*$', ': {{moi.TEN}}')
t.sub(t.find('Tên doanh nghiệp viết bằng tiếng nước'), r':' + D + '*$', ': {{moi.ten_nn}}')
t.sub(t.find('Tên doanh nghiệp viết tắt'), r':' + D + '*$', ': {{moi.ten_vt}}')
addr(t, 'moi.ts')
two(t, 'Điện thoại', 'moi.dt', 'moi.fax')
i = two(t, 'Thư điện tử', 'moi.email', 'moi.web')
t.noshape(i)
t.put(t.find('Đồng thời thay đổi địa chỉ nhận thông báo thuế'), '{{x:moi.dcthue}} ', True)
zones(t)
t.sub(t.find('Vốn điều lệ đã đăng ký'), r':' + D + '*$', ': {{cu.von}} VNĐ ({{cu.von_chu}})')
t.sub(t.find('Vốn điều lệ sau khi'), r':' + D + '*$', ': {{von}} VNĐ ({{von_chu}})')
i = t.find('Có hiển thị')
t.noshape(i)
t.sub(i, r'Có\s+Không\s*$', 'Có {{x:0}}          Không {{x:0}}')
t.sub(t.find('Thời điểm thay đổi vốn'), r':' + D + '*$', ': {{moi.ngayvon}}')
t.sub(t.find('Hình thức tăng'), r':' + D + '*$', ': {{moi.htvon}}')
funding(t)
assets(t)
i = t.find('Mệnh giá')
t.sub(i, r':' + D + '*$', ': {{menhgia}}')
for lab in ('Cổ phần phổ thông', 'Tổng số'):
    i = t.find(lab)
    for k, v in enumerate(('{{socp}}', '{{von_cp}}', '{{tl_cp}}'), 1):
        t.put(i + k, v, size=20)
assert t.text(t.p[167]).startswith('THÔNG BÁO THAY ĐỔI NGÀNH')
t.row(174, 'them', ['{{.stt}}', '{{.ten}}', '{{.ma}}', '{{.chinh?}}'])
t.row(184, 'bo', ['{{.stt}}', '{{.ten}}', '{{.ma}}', ''])
t.sub(383, r'^.*$', '{{moi.capnhat}}')
t.i = 390
i = t.find('Đề nghị Quý Cơ quan cấp Giấy xác nhận')
t.noshape(i)
t.put(i, ' {{x:moi.gxn}}')
t.sign(t.find('(Ký và ghi'), 'dd.hoten')
# "Doanh nghiệp chọn và kê khai vào trang tương ứng": trang nào không thay đổi thì bỏ.
# Phần chưa hỗ trợ (vốn DNTN, đại diện uỷ quyền, cổ đông NĐT nước ngoài, thông tin thuế, hiệu đính): bỏ hẳn.
t.wrap(28, 34, 'c.ten')
t.wrap(35, 61, 'c.dc')
t.wrap(62, 66, 'c.dstv')
t.wrap(166, 166, 'c.giamvon')
t.wrap(67, 165, 'c.von')
t.wrap(167, 203, 'c.nganh')
t.wrap(378, 381, 'c.hl')
t.wrap(382, 385, 'c.capnhat')
for i in (31, 33, 384, 385):         # dòng chấm thừa sau khi đã điền
    t.rm(i, i)
t.rm(204, 244)
t.rm(245, 312)
t.rm(313, 377)
t.rm(387, 392)
t.save('mau-12')

t = notice('m27')
D3 = lambda k: 'ngày {{%s.d~}} tháng {{%s.m~}} năm {{%s.y~}}' % (k, k, k)
i = t.find('Thông báo tạm ngừng')
t.sub(i, r'từ ' + DATE + 'đến hết ' + DATE + '$', 'từ ' + D3('tn1') + ' đến hết ' + D3('tn2'))
t.sub(t.find('Lý do tạm ngừng'), r':' + D + '*$', ': {{lydo_tn}}')
t.sub(t.find('Họ, chữ đệm và tên'), r':' + D + '*$', ': {{dd.hoten}}')
t.sub(t.find('Số điện thoại'), r':' + D + '*$', ': {{dd.dt}}')
t.sub(t.find('Địa chỉ thư'), r':' + D + '*$', ': {{dd.email}}')
i = t.find('Thông báo tiếp tục kinh doanh kể từ')
t.sub(i, r'từ ' + DATE + '$', 'từ ' + D3('tt1'))
t.sub(t.find('Lý do tiếp tục'), r':' + D + '*$', ': {{lydo_tt}}')
t.sign(t.find('(Ký và'), 'dd.hoten')
t.save('mau-27')

t = notice('m30')
i = t.find('Doanh nghiệp gửi kèm Thông báo này bản sao sổ')
t.wrap(i, i, 'la_cp')
t.sign(t.find('(Ký và'), 'dd.hoten')
t.save('mau-30')

t = Tpl('hkd1')
head(t)
ident(t, 'dd', 'Tôi là')
phone_mail(t, 'dd')
t.sub(t.find('Dân tộc'), r'Dân tộc:.*$', 'Dân tộc: {{dd.dt2}}       Quốc tịch: {{dd.qt}}')
addr(t, 'dd.tt')
addr(t, 'dd.dc')
for lab, k in (('Tên hộ kinh doanh viết bằng tiếng Việt', 'TEN'), ('Tên hộ kinh doanh viết bằng tiếng nước', 'ten_nn'), ('Tên hộ kinh doanh viết tắt', 'ten_vt')):
    t.sub(t.find(lab), r':' + D + '*$', ': {{%s}}' % k)
addr(t, 'ts')
i = t.find('Điện thoại')
t.sub(i, r':\t', ': {{ts.dt~}}\t')
t.sub(i, r':' + D + '*$', ': {{ts.fax~}}')
two(t, 'Thư điện tử', 'ts.email', 'ts.web')
i = t.find('Không kinh doanh tại trụ sở')
t.noshape(i)
t.sub(i, r'^\s+', '{{x:khongtruso}} ')
t.row(40, 'nganh', ['{{.stt}}', '{{.ten}}', '{{.ma}}', '{{.chinh?}}'])
t.sub(t.find('Tổng số (bằng số'), r':' + D + '*$', ': {{von}} VNĐ ({{von_chu}})')
t.sub(t.find('5.3. Tổng số lao động'), r':' + D + '*$', ': {{laodong}}')
t.noshape(t.find('5.4.'))
i = t.find('Phương pháp kê khai')
t.noshape(i)
t.put(i, '{{x:1}} ', True)
t.put(t.find('Phương pháp khoán'), '{{x:0}} ', True)
i = t.find('Cá nhân')
t.noshape(i)
t.put(i, '{{x:hkd.cn}} ', True)
t.put(t.find('Các thành viên hộ'), '{{x:hkd.gd}} ', True)
t.row(81, 'hgd', ['{{.stt?}}', '{{.hoten?}}', '{{.ns?}}', '{{.cccd?}}', '{{.gt?}}', '{{.qt?}}', '{{.dt2?}}', '{{.dcll?}}', '{{.dcll?}}', ''], 18)
t.sign(t.find('(Ký và'), 'dd.hoten')
t.save('mau-01-hkd')
print('OK', sorted(os.listdir(OUT)))
