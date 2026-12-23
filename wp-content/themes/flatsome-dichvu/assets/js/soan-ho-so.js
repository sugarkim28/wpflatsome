/**
 * Soạn hồ sơ nhanh [sgd_soan_ho_so]: chọn thủ tục → điền từng bước → tải bộ hồ sơ Word.
 * Dữ liệu chỉ lưu trong trình duyệt của khách (localStorage), không gửi về máy chủ.
 */
( function () {
	'use strict';
	var root = document.getElementById( 'sgd-shs' );
	if ( ! root ) {
		return;
	}
	var BASE = root.getAttribute( 'data-base' ), VER = root.getAttribute( 'data-ver' ) || '1', KEY = 'sgdHoSo';
	var CITY = [ 'Hà Nội', 'Hồ Chí Minh', 'Hải Phòng', 'Đà Nẵng', 'Huế', 'Cần Thơ', 'Đồng Nai', 'Quảng Ninh', 'Bắc Ninh' ];
	var PROV = [ 'An Giang', 'Cà Mau', 'Cao Bằng', 'Đắk Lắk', 'Điện Biên', 'Đồng Tháp', 'Gia Lai', 'Hà Tĩnh', 'Hưng Yên', 'Khánh Hòa', 'Lai Châu', 'Lâm Đồng', 'Lạng Sơn', 'Lào Cai', 'Nghệ An', 'Ninh Bình', 'Phú Thọ', 'Quảng Ngãi', 'Quảng Trị', 'Sơn La', 'Tây Ninh', 'Thái Nguyên', 'Thanh Hóa', 'Tuyên Quang', 'Vĩnh Long' ];
	var TINH = CITY.map( function ( x ) {
		return 'Thành phố ' + x;
	} ).concat( PROV.map( function ( x ) {
		return 'Tỉnh ' + x;
	} ) );
	var KIND = [ [ '1tv', 'Công ty TNHH một thành viên' ], [ '2tv', 'Công ty TNHH hai thành viên trở lên' ], [ 'cp', 'Công ty cổ phần' ] ];

	/* ================= Thủ tục ================= */
	var FLOWS = {
		tnhh1: { icon: '1TV', group: 'Thành lập', name: 'Thành lập công ty TNHH một thành viên', docs: 'Mẫu 2 · Điều lệ · Mẫu 10', kind: '1tv', steps: [ 'ten', 'nganh', 'csh', 'von1', 'dd', 'thue', 'uq', 'xong' ] },
		tnhh2: { icon: '2TV', group: 'Thành lập', name: 'Thành lập công ty TNHH hai thành viên trở lên', docs: 'Mẫu 3 · Mẫu 6 · Điều lệ · Mẫu 10', kind: '2tv', steps: [ 'ten', 'nganh', 'tv', 'dd', 'thue', 'uq', 'xong' ] },
		cp: { icon: 'CP', group: 'Thành lập', name: 'Thành lập công ty cổ phần', docs: 'Mẫu 4 · Mẫu 7 · Điều lệ · Mẫu 10', kind: 'cp', steps: [ 'ten', 'nganh', 'tv', 'dd', 'thue', 'uq', 'xong' ] },
		hkd: { icon: 'HKD', group: 'Thành lập', name: 'Đăng ký hộ kinh doanh', docs: 'Mẫu 1 hộ kinh doanh', kind: 'hkd', steps: [ 'ten', 'nganh', 'chuho', 'vonhkd', 'uq', 'xong' ] },
		thaydoi: { icon: 'TĐ', group: 'Doanh nghiệp đang hoạt động', name: 'Thay đổi tên, địa chỉ, vốn, ngành nghề', docs: 'Mẫu 12 · Quyết định / Nghị quyết · Biên bản họp', old: 1, steps: [ 'dn', 'chon', 'noidung', 'nguoi', 'uq', 'xong' ] },
		tamngung: { icon: 'TN', group: 'Doanh nghiệp đang hoạt động', name: 'Tạm ngừng / tiếp tục kinh doanh', docs: 'Mẫu 27 · Quyết định / Nghị quyết · Biên bản họp', old: 1, steps: [ 'dn', 'tamngung', 'nguoi', 'uq', 'xong' ] },
		giaithe: { icon: 'GT', group: 'Doanh nghiệp đang hoạt động', name: 'Giải thể doanh nghiệp', docs: 'Quyết định / Nghị quyết giải thể · Biên bản họp · Mẫu 30', old: 1, steps: [ 'dn', 'giaithe', 'nguoi', 'uq', 'xong' ] }
	};

	/* ================= Trạng thái ================= */
	var S = { flow: '', step: 0, d: {} }, vsic = [], jobs = 0;
	try {
		S = Object.assign( S, JSON.parse( localStorage.getItem( KEY ) || '{}' ) );
	} catch ( e ) {}
	if ( ! FLOWS[ S.flow ] ) {
		S.flow = '';
		S.step = 0;
	}
	function save() {
		try {
			localStorage.setItem( KEY, JSON.stringify( S ) );
		} catch ( e ) {}
	}
	function D( k ) {
		var v = S.d[ k ];
		return undefined === v || null === v ? '' : v;
	}
	function list( k ) {
		return Array.isArray( S.d[ k ] ) ? S.d[ k ] : ( S.d[ k ] = [] );
	}
	function flow() {
		return FLOWS[ S.flow ];
	}
	function kind() {
		return flow().kind || D( 'loai' ) || '1tv';
	}

	/* ================= Tiện ích ================= */
	function esc( s ) {
		return String( s ).replace( /[&<>"']/g, function ( c ) {
			return '&#' + c.charCodeAt( 0 ) + ';';
		} );
	}
	function num( v ) {
		return parseInt( String( v || '' ).replace( /\D/g, '' ), 10 ) || 0;
	}
	function fmt( n ) {
		return n ? String( n ).replace( /\B(?=(\d{3})+(?!\d))/g, '.' ) : '';
	}
	function pct( a, b ) {
		return a && b ? String( Math.round( a / b * 10000 ) / 100 ).replace( '.', ',' ) : '';
	}
	function up( s ) {
		return String( s || '' ).toLocaleUpperCase( 'vi' );
	}
	function dmy( iso ) {
		var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec( iso || '' );
		return m ? m[ 3 ] + '/' + m[ 2 ] + '/' + m[ 1 ] : '';
	}
	function parts( iso ) {
		var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec( iso || '' );
		return m ? { d: m[ 3 ], m: m[ 2 ], y: m[ 1 ], full: m[ 3 ] + '/' + m[ 2 ] + '/' + m[ 1 ] } : { d: '', m: '', y: '', full: '' };
	}
	function iso( dt ) {
		return dt.getFullYear() + '-' + ( '0' + ( dt.getMonth() + 1 ) ).slice( -2 ) + '-' + ( '0' + dt.getDate() ).slice( -2 );
	}
	/** Số thành chữ tiếng Việt. */
	function words( n ) {
		var d = [ 'không', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín' ];
		function three( x, full ) {
			var a = Math.floor( x / 100 ), b = Math.floor( x % 100 / 10 ), c = x % 10, r = [];
			if ( a || full ) {
				r.push( d[ a ] + ' trăm' );
			}
			if ( b > 1 ) {
				r.push( d[ b ] + ' mươi' );
			} else if ( 1 === b ) {
				r.push( 'mười' );
			} else if ( c && ( a || full ) ) {
				r.push( 'lẻ' );
			}
			if ( c ) {
				r.push( 1 === c && b > 1 ? 'mốt' : 5 === c && b ? 'lăm' : 4 === c && b > 1 ? 'tư' : d[ c ] );
			}
			return r.join( ' ' );
		}
		/** Đọc phần dưới 1 tỷ; full = đứng sau hàng tỷ nên phải đọc đủ hàng trăm. */
		function below( x, full ) {
			var out = [];
			[ [ 1e6, ' triệu' ], [ 1e3, ' nghìn' ], [ 1, '' ] ].forEach( function ( u ) {
				var g = Math.floor( x / u[ 0 ] ) % 1000;
				if ( g ) {
					out.push( three( g, full || out.length > 0 ) + u[ 1 ] );
				}
			} );
			return out.join( ' ' );
		}
		if ( ! n ) {
			return '';
		}
		var ty = Math.floor( n / 1e9 ), rest = n % 1e9, s = [];
		if ( ty ) {
			s.push( ( ty >= 1e9 ? words( ty ).replace( / đồng$/, '' ).toLowerCase() : below( ty, false ) ) + ' tỷ' );
		}
		if ( rest ) {
			s.push( below( rest, ty > 0 ) );
		}
		s = s.join( ' ' );
		return s.charAt( 0 ).toUpperCase() + s.slice( 1 ) + ' đồng';
	}
	function slug( s ) {
		return String( s ).normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /đ/g, 'd' ).replace( /Đ/g, 'D' ).toLowerCase().replace( /[^a-z0-9]+/g, '-' ).replace( /^-|-$/g, '' ).slice( 0, 80 );
	}

	/* ================= Ô nhập ================= */
	/** f: { k, l(nhãn), t(loại), req, w(1..6 cột), o(lựa chọn), h(gợi ý), ph, re(vẽ lại bước) } */
	function input( f, val, attr ) {
		var id = 'shs-' + ( attr + f.k ).replace( /[^a-z0-9]+/gi, '-' ), a = ' id="' + id + '" ' + attr + ' data-k="' + f.k + '"' + ( f.re ? ' data-re="1"' : '' ) + ( f.h ? ' aria-describedby="' + id + '-h"' : '' ), h;
		var ph = f.ph ? ' placeholder="' + esc( f.ph ) + '"' : '';
		if ( 'radio' === f.t ) {
			return '<fieldset class="shs-f shs-w' + ( f.w || 6 ) + '"><legend>' + esc( f.l ) + '</legend><div class="shs-radios">' + f.o.map( function ( o ) {
				return '<label><input type="radio" name="' + id + '" value="' + esc( o[ 0 ] ) + '" ' + attr + ' data-k="' + f.k + '"' + ( f.re ? ' data-re="1"' : '' ) + ( String( val || f.d || '' ) === o[ 0 ] ? ' checked' : '' ) + '> <span>' + esc( o[ 1 ] ) + '</span></label>';
			} ).join( '' ) + '</div>' + ( f.h ? '<small>' + esc( f.h ) + '</small>' : '' ) + '</fieldset>';
		}
		if ( 'check' === f.t ) {
			return '<div class="shs-f shs-w' + ( f.w || 6 ) + '"><label class="shs-check"><input type="checkbox"' + a + ( val ? ' checked' : '' ) + '> <span>' + esc( f.l ) + '</span></label>' + ( f.h ? '<small id="' + id + '-h">' + esc( f.h ) + '</small>' : '' ) + '</div>';
		}
		if ( 'select' === f.t ) {
			h = '<select' + a + '>' + f.o.map( function ( o ) {
				return '<option value="' + esc( o[ 0 ] ) + '"' + ( String( val || f.d || '' ) === String( o[ 0 ] ) ? ' selected' : '' ) + '>' + esc( o[ 1 ] ) + '</option>';
			} ).join( '' ) + '</select>';
		} else if ( 'area' === f.t ) {
			h = '<textarea rows="3"' + a + ph + '>' + esc( val ) + '</textarea>';
		} else {
			h = '<input type="' + ( 'date' === f.t ? 'date' : 'mail' === f.t ? 'email' : 'text' ) + '"' + a + ph
				+ ( 'money' === f.t ? ' data-money="1"' : '' ) + ( 'money' === f.t || 'num' === f.t ? ' inputmode="numeric"' : '' )
				+ ( 'tinh' === f.t ? ' list="shs-tinh"' : '' ) + ( 'date' === f.t ? ' min="1900-01-01" max="2099-12-31"' : '' )
				+ ' value="' + esc( val ) + '" autocomplete="off">';
		}
		return '<div class="shs-f shs-w' + ( f.w || 3 ) + '"><label for="' + id + '">' + esc( f.l ) + ( f.req ? ' <b aria-hidden="true">*</b>' : '' ) + '</label>' + h
			+ ( 'money' === f.t ? '<small class="shs-words">' + esc( words( num( val ) ) ) + '</small>' : '' ) + ( f.h ? '<small id="' + id + '-h">' + esc( f.h ) + '</small>' : '' ) + '</div>';
	}
	function addrF( p, req ) {
		return [
			{ k: p + 'sn', l: 'Số nhà, đường, tổ/ấp/thôn', w: 6, req: req, ph: 'VD: 12 Nguyễn Trãi, khu phố 3' },
			{ k: p + 'xa', l: 'Xã / Phường / Đặc khu', req: req, ph: 'VD: Phường Bến Thành', h: 'Ghi theo tên mới sau sáp nhập (không còn cấp quận, huyện).' },
			{ k: p + 'tinh', l: 'Tỉnh / Thành phố', t: 'tinh', req: req, ph: 'Gõ để chọn' }
		];
	}
	/** Khối thông tin cá nhân; g = giá trị hiện có (để ẩn/hiện nơi thường trú). */
	function personF( p, g, opt ) {
		opt = opt || {};
		var f = [
			{ k: p + 'hoten', l: 'Họ và tên', req: 1 },
			{ k: p + 'cccd', l: 'Số định danh cá nhân (CCCD)', t: 'num', req: 1, ph: '12 số' },
			{ k: p + 'ns', l: 'Ngày sinh', t: 'date', req: 1, w: 2 },
			{ k: p + 'gt', l: 'Giới tính', t: 'select', req: 1, w: 2, o: [ [ '', '– Chọn –' ], [ 'Nam', 'Nam' ], [ 'Nữ', 'Nữ' ] ] },
			{ k: p + 'dt2', l: 'Dân tộc', w: 2, d: 'Kinh', ph: 'Kinh' }
		];
		if ( opt.short ) {
			return f.slice( 0, 4 ).concat( [ { k: p + 'dt', l: 'Điện thoại', t: 'num', w: 2 } ] );
		}
		f.push( { h3: opt.addr || 'Địa chỉ liên lạc' } );
		f = f.concat( addrF( p + 'dc.', 1 ) );
		if ( ! opt.noContact ) {
			f.push( { k: p + 'dt', l: 'Điện thoại', t: 'num' }, { k: p + 'email', l: 'Email', t: 'mail' } );
		}
		if ( opt.tt ) {
			f.push( { k: p + 'ttkhac', l: 'Nơi thường trú khác địa chỉ ' + ( opt.addr ? 'nơi ở hiện tại' : 'liên lạc' ), t: 'check', re: 1 } );
			if ( g( p + 'ttkhac' ) ) {
				f = f.concat( addrF( p + 'tt.', 1 ) );
			}
		}
		return f;
	}

	/* ================= Các bước ================= */
	var STEP = {
		ten: { l: 'Tên & trụ sở', f: function () {
			var h = 'hkd' === kind(), vi = { '1tv': 'CÔNG TY TNHH ABC', '2tv': 'CÔNG TY TNHH ABC', cp: 'CÔNG TY CỔ PHẦN ABC', hkd: 'HỘ KINH DOANH NGUYỄN VĂN A' }[ kind() ];
			var f = [
				{ k: 'ten', l: h ? 'Tên hộ kinh doanh' : 'Tên công ty bằng tiếng Việt', w: 6, req: 1, ph: 'VD: ' + vi, h: ( h ? 'Gồm “Hộ kinh doanh” + tên riêng, không trùng trong phạm vi cấp xã.' : 'Gồm loại hình + tên riêng, không trùng hoặc gây nhầm lẫn với doanh nghiệp đã đăng ký trên toàn quốc.' ) },
				{ k: 'ten_nn', l: 'Tên tiếng nước ngoài (nếu có)' }, { k: 'ten_vt', l: 'Tên viết tắt (nếu có)' },
				{ h3: h ? 'Trụ sở hộ kinh doanh' : 'Địa chỉ trụ sở chính' }
			].concat( addrF( 'ts.', 1 ), [ { k: 'ts.dt', l: 'Điện thoại', t: 'num', req: ! h }, { k: 'ts.email', l: 'Email', t: 'mail' }, { k: 'ts.web', l: 'Website' }, { k: 'ts.fax', l: 'Số fax' } ] );
			return f.concat( h ? [ { k: 'khongtruso', l: 'Không kinh doanh tại trụ sở (không có địa điểm kinh doanh cố định)', t: 'check' } ] : ZONE );
		} },
		nganh: { l: 'Ngành nghề', html: function () {
			return trades( 'nganh', 'Thêm các ngành dự định kinh doanh, chọn 1 ngành chính.', true );
		} },
		csh: { l: 'Chủ sở hữu', f: function () {
			return [ { note: 'Dành cho chủ sở hữu là cá nhân Việt Nam. Chủ sở hữu là tổ chức hoặc người nước ngoài cần hồ sơ khác – bấm “Nhờ chuyên viên” để được hỗ trợ.' } ].concat( personF( 'csh.', D, { tt: 1 } ) );
		} },
		von1: { l: 'Vốn điều lệ', f: function () {
			return [ { k: 'von', l: 'Vốn điều lệ (VNĐ)', t: 'money', req: 1, w: 6, h: 'Góp bằng Đồng Việt Nam, phải góp đủ trong 90 ngày kể từ ngày được cấp Giấy chứng nhận.' } ];
		} },
		tv: { l: function () {
			return 'cp' === kind() ? 'Cổ đông & vốn' : 'Thành viên & vốn';
		}, html: function () {
			return members( true );
		} },
		dd: { l: 'Người đại diện', f: function () {
			var k = kind(), o = [ [ '', '– Chọn –' ] ], cd = '1tv' === k ? [ 'Chủ tịch công ty kiêm Giám đốc', 'Chủ tịch công ty', 'Giám đốc', 'Tổng giám đốc' ] : '2tv' === k ? [ 'Chủ tịch Hội đồng thành viên kiêm Giám đốc', 'Chủ tịch Hội đồng thành viên', 'Giám đốc', 'Tổng giám đốc' ] : [ 'Chủ tịch Hội đồng quản trị kiêm Giám đốc', 'Chủ tịch Hội đồng quản trị', 'Giám đốc', 'Tổng giám đốc' ];
			if ( '1tv' === k ) {
				o.push( [ 'csh', 'Chủ sở hữu' + ( D( 'csh.hoten' ) ? ': ' + D( 'csh.hoten' ) : '' ) ] );
			} else {
				list( 'tv' ).forEach( function ( m, i ) {
					o.push( [ 'tv' + i, ( m.hoten || 'Người thứ ' + ( i + 1 ) ) ] );
				} );
			}
			o.push( [ 'khac', 'Người khác' ] );
			var f = [ { k: 'dd.la', l: 'Người đại diện theo pháp luật là', t: 'select', o: o, req: 1, re: 1 }, { k: 'dd.cd', l: 'Chức danh', t: 'select', req: 1, o: [ [ '', '– Chọn –' ] ].concat( cd.map( function ( x ) {
				return [ x, x ];
			} ) ) } ];
			if ( 'khac' === D( 'dd.la' ) ) {
				f = f.concat( personF( 'dd.', D, { tt: 1 } ) );
			}
			f.push( { h3: 'Giám đốc / Tổng giám đốc' }, { k: 'gd.la', l: 'Giám đốc / Tổng giám đốc là', t: 'select', re: 1, w: 6, o: [ [ '', 'Chính người đại diện theo pháp luật' ], [ 'khac', 'Người khác' ] ] } );
			if ( D( 'gd.la' ) ) {
				f = f.concat( personF( 'gd.', D, { short: 1 } ) );
			}
			f.push( { h3: 'Kế toán trưởng / Phụ trách kế toán' }, { k: 'kt.co', l: 'Đã có kế toán (chưa có thì bỏ qua, bổ sung sau)', t: 'check', re: 1 } );
			return D( 'kt.co' ) ? f.concat( personF( 'kt.', D, { short: 1 } ) ) : f;
		} },
		thue: { l: 'Thuế & lao động', f: function () {
			return [
				{ k: 'laodong', l: 'Tổng số lao động dự kiến', t: 'num', req: 1 },
				{ k: 'vat', l: 'Phương pháp tính thuế GTGT', t: 'radio', d: 'kt', o: [ [ 'kt', 'Khấu trừ' ], [ 'gt', 'Trực tiếp trên GTGT' ], [ 'ds', 'Trực tiếp trên doanh số' ], [ 'kn', 'Không phải nộp thuế GTGT' ] ], h: 'Phần lớn công ty chọn “Khấu trừ”.' },
				{ k: 'bhxh', l: 'Phương thức đóng bảo hiểm xã hội', t: 'radio', d: '1', o: [ [ '1', 'Hằng tháng' ], [ '3', '03 tháng một lần' ], [ '6', '06 tháng một lần' ] ], h: '03 hoặc 06 tháng chỉ dành cho ngành chính là nông, lâm, ngư, diêm nghiệp trả lương theo sản phẩm, theo khoán.' },
				{ note: 'Theo mặc định: hạch toán độc lập, năm tài chính 01/01 – 31/12, ngày bắt đầu hoạt động là ngày được cấp Giấy chứng nhận. Khác mặc định thì sửa trực tiếp trong file Word.' }
			];
		} },
		chuho: { l: 'Chủ hộ', html: function () {
			var h = fields( personF( 'dd.', D, { tt: 1, addr: 'Nơi ở hiện tại' } ).concat( [ { h3: 'Chủ thể thành lập' }, { k: 'hkdloai', l: 'Hộ kinh doanh do', t: 'radio', d: 'cn', re: 1, o: [ [ 'cn', 'Một cá nhân thành lập' ], [ 'gd', 'Các thành viên hộ gia đình thành lập' ] ] } ] ) );
			return h + ( 'gd' === D( 'hkdloai' ) ? people( 'hgd', 'Thành viên hộ gia đình', 'Kê khai cả chủ hộ trong danh sách này.' ) : '' );
		} },
		vonhkd: { l: 'Vốn & lao động', f: function () {
			return [ { k: 'von', l: 'Vốn kinh doanh (VNĐ)', t: 'money', req: 1 }, { k: 'laodong', l: 'Tổng số lao động dự kiến', t: 'num', req: 1 }, { note: 'Phương pháp tính thuế được chọn sẵn là “Kê khai” vì thuế khoán đã bỏ từ năm 2026.' } ];
		} },

		dn: { l: 'Doanh nghiệp', f: function () {
			return [
				{ k: 'loai', l: 'Loại hình', t: 'radio', d: '1tv', o: KIND, re: 1 },
				{ k: 'ten', l: 'Tên doanh nghiệp (hiện tại)', w: 6, req: 1 }, { k: 'mst', l: 'Mã số doanh nghiệp / Mã số thuế', t: 'num', req: 1 }, { k: 'so_vb', l: 'Số thông báo (nếu có)', ph: 'VD: 01/TB' },
				{ h3: 'Trụ sở chính hiện tại' }
			].concat( addrF( 'ts.', 1 ) );
		} },
		chon: { l: 'Nội dung thay đổi', f: function () {
			return [
				{ note: 'Chọn một hoặc nhiều nội dung – tất cả nằm chung một bộ hồ sơ.' },
				{ k: 'c.ten', l: 'Tên doanh nghiệp', t: 'check', w: 3 }, { k: 'c.dc', l: 'Địa chỉ trụ sở chính', t: 'check', w: 3 },
				{ k: 'c.von', l: 'Vốn điều lệ', t: 'check', w: 3 }, { k: 'c.nganh', l: 'Ngành, nghề kinh doanh', t: 'check', w: 3 },
				{ k: 'c.hl', l: 'Khai chủ sở hữu hưởng lợi', t: 'check', w: 3, h: 'Dành cho doanh nghiệp lập trước 01/7/2025 chưa khai.' },
				{ k: 'c.capnhat', l: 'Cập nhật, bổ sung thông tin khác', t: 'check', w: 3, h: 'Số điện thoại, email, số CCCD, địa giới hành chính mới…' }
			];
		} },
		noidung: { l: 'Thông tin mới', html: function () {
			var h = '', k = kind();
			if ( D( 'c.ten' ) ) {
				h += fields( [ { h3: 'Tên mới' }, { k: 'moi.ten', l: 'Tên tiếng Việt sau khi thay đổi', w: 6, req: 1 }, { k: 'moi.ten_nn', l: 'Tên tiếng nước ngoài (nếu có)' }, { k: 'moi.ten_vt', l: 'Tên viết tắt (nếu có)' } ] );
			}
			if ( D( 'c.dc' ) ) {
				h += fields( [ { h3: 'Trụ sở mới' } ].concat( addrF( 'moi.ts.', 1 ), [ { k: 'moi.dt', l: 'Điện thoại', t: 'num' }, { k: 'moi.email', l: 'Email', t: 'mail' }, { k: 'moi.dcthue', l: 'Đồng thời đổi địa chỉ nhận thông báo thuế theo trụ sở mới', t: 'check' } ], ZONE ) );
			}
			if ( D( 'c.von' ) ) {
				h += fields( [ { h3: 'Vốn điều lệ' }, { k: 'cu.von', l: 'Vốn đã đăng ký (VNĐ)', t: 'money', req: 1 } ].concat( '2tv' === k ? [ { note: 'Vốn sau thay đổi được cộng từ phần vốn góp của từng thành viên ở bước “Người ký & thành viên”.' } ] : [ { k: 'von', l: 'Vốn sau khi thay đổi (VNĐ)', t: 'money', req: 1 } ], 'cp' === k ? [ { k: 'menhgia', l: 'Mệnh giá cổ phần (VNĐ)', t: 'money', d: '10.000', req: 1 } ] : [], [
					{ k: 'moi.ngayvon', l: 'Thời điểm thay đổi vốn', t: 'date', req: 1 },
					{ k: 'moi.htvon', l: 'Hình thức tăng, giảm vốn', w: 6, req: 1, ph: '1tv' === k ? 'VD: Chủ sở hữu góp thêm vốn' : '2tv' === k ? 'VD: Tăng vốn góp của các thành viên' : 'VD: Chào bán cổ phần cho cổ đông hiện hữu' }
				] ) );
			}
			if ( D( 'c.nganh' ) ) {
				h += '<h3>Ngành nghề bổ sung</h3>' + trades( 'them', 'Ngành mới thêm vào. Chỉ chọn “ngành chính” khi muốn đổi ngành chính.', true ) + '<h3>Ngành nghề bỏ bớt</h3>' + trades( 'bo', 'Ngành đã đăng ký nay không kinh doanh nữa (nếu có).', false );
			}
			if ( D( 'c.capnhat' ) ) {
				h += fields( [ { h3: 'Cập nhật thông tin khác' }, { k: 'moi.capnhat', l: 'Nội dung cập nhật', t: 'area', w: 6, req: 1, ph: 'VD: Số điện thoại công ty: 0900 000 000\nĐịa chỉ theo địa giới mới: …', h: 'Mỗi nội dung ghi một dòng.' } ] );
			}
			return h ? h + fields( [ { k: 'moi.gxn', l: 'Đề nghị cấp Giấy xác nhận thay đổi nội dung đăng ký doanh nghiệp', t: 'check' } ].concat( D( 'c.dc' ) ? [] : [ ZONE[ 1 ] ] ) ) : ( D( 'c.hl' ) ? '<p class="shs-note">Thông tin chủ sở hữu hưởng lợi lấy từ bước tiếp theo.</p>' : '<p class="shs-note is-warn">Bạn chưa chọn nội dung thay đổi ở bước trước.</p>' );
		} },
		tamngung: { l: 'Thời gian', f: function () {
			var f = [ { k: 'tnloai', l: 'Thủ tục', t: 'radio', d: 'tam', re: 1, o: [ [ 'tam', 'Tạm ngừng kinh doanh' ], [ 'tiep', 'Tiếp tục kinh doanh trước thời hạn' ] ] } ];
			return f.concat( 'tiep' === D( 'tnloai' ) ? [ { k: 'tt1', l: 'Tiếp tục kinh doanh từ ngày', t: 'date', req: 1, re: 1 }, { k: 'lydo_tt', l: 'Lý do', w: 6, req: 1 } ] : [
				{ k: 'tn1', l: 'Tạm ngừng từ ngày', t: 'date', req: 1, re: 1 }, { k: 'tn2', l: 'Đến hết ngày', t: 'date', req: 1, re: 1 },
				{ k: 'lydo_tn', l: 'Lý do tạm ngừng', w: 6, req: 1, ph: 'VD: Khó khăn về tài chính, chưa tìm được khách hàng' },
				{ note: 'Mỗi lần tối đa 12 tháng, liên tiếp không quá 24 tháng; gửi thông báo chậm nhất 03 ngày làm việc trước ngày tạm ngừng.' }
			] );
		} },
		giaithe: { l: 'Phương án giải thể', f: function () {
			return [
				{ k: 'gt.lydo', l: 'Lý do giải thể', w: 6, req: 1, ph: 'VD: Kinh doanh không hiệu quả' },
				{ k: 'gt.han', l: 'Hoàn tất thanh lý hợp đồng, thanh toán nợ trước ngày', t: 'date', req: 1, h: 'Không quá 06 tháng kể từ ngày thông qua nghị quyết, quyết định.' },
				{ k: 'gt.no', l: 'Tình trạng nợ, nghĩa vụ tài sản', t: 'area', w: 6, d: '', ph: 'Để trống nếu công ty không còn khoản nợ nào' },
				{ k: 'gt.ld', l: 'Phương án với người lao động', t: 'area', w: 6, ph: 'Để trống nếu công ty không còn sử dụng lao động' },
				{ note: 'Trình tự: gửi quyết định giải thể trong 07 ngày làm việc kể từ ngày thông qua → thanh toán hết nợ, chấm dứt hiệu lực mã số thuế → nộp Mẫu 30 trong 05 ngày làm việc kể từ ngày trả hết nợ. Mẫu 30 cam kết đã trả hết nợ nên chỉ ký, nộp khi đã hoàn tất.' }
			];
		} },
		nguoi: { l: 'Người ký & thành viên', html: function () {
			var k = kind(), full = fullMembers(), h = fields( [ { h3: 'Người đại diện theo pháp luật' } ].concat( personF( 'dd.', D, { } ), [ { k: 'dd.cd', l: 'Chức danh', w: 6, ph: 'VD: Giám đốc', req: 1 } ] ) );
			if ( '1tv' === k ) {
				h += fields( [ { h3: 'Chủ sở hữu (cá nhân)' }, { k: 'csh.khac', l: 'Chủ sở hữu không phải là người đại diện theo pháp luật', t: 'check', re: 1 } ].concat( D( 'csh.khac' ) ? personF( 'csh.', D, { noContact: 1 } ) : [] ) );
			} else {
				h += '<h3>' + ( board() ? 'Thành viên Hội đồng quản trị' : 'cp' === k ? 'Cổ đông dự họp' : 'Thành viên công ty' ) + '</h3>' + members( full );
				h += fields( [ { k: 'hop.chutoa', l: 'Chủ tọa cuộc họp', req: 1, h: 'cp' === k ? 'Thường là Chủ tịch Hội đồng quản trị.' : 'Chủ tịch Hội đồng thành viên.' }, { k: 'hop.thuky', l: 'Người ghi biên bản', req: 1 } ] );
			}
			return h + fields( [ { h3: 'Quyết định / Nghị quyết' }, { k: 'so_qd', l: 'Số văn bản', ph: '1tv' === k ? 'VD: 01/QĐ-CSH' : 'VD: 01/NQ' }, { k: 'qd.ngay', l: 'Ngày ký' + ( '1tv' === k ? '' : ' / ngày họp' ), t: 'date', req: 1 } ] );
		} },
		uq: { l: 'Người nộp hồ sơ', f: function () {
			var f = [ { k: 'uq.co', l: 'Ai nộp hồ sơ?', t: 'radio', d: '', re: 1, o: [ [ '', 'hkd' === kind() ? 'Chủ hộ tự nộp' : 'Người đại diện theo pháp luật tự nộp' ], [ '1', 'Ủy quyền cho người khác nộp' ] ] } ];
			return D( 'uq.co' ) ? f.concat( personF( 'uq.', D, {} ), [ { note: 'Theo Nghị định 296/2026, khi thành lập hoặc đổi thành viên, cổ đông sáng lập, người đại diện, cả người ủy quyền và người được ủy quyền phải xác thực điện tử (VNeID).' } ] ) : f;
		} },
		xong: { l: 'Tải hồ sơ', html: finish }
	};
	var ZONE = [
		{ k: 'khu', l: 'Trụ sở nằm trong', t: 'select', o: [ [ '', 'Không thuộc các khu dưới đây' ], [ 'kcn', 'Khu công nghiệp' ], [ 'kcx', 'Khu chế xuất' ], [ 'kkt', 'Khu kinh tế' ], [ 'cnc', 'Khu công nghệ cao' ] ], w: 6 },
		{ k: 'datbien', l: 'Doanh nghiệp có Giấy chứng nhận quyền sử dụng đất tại đảo, xã/phường biên giới, ven biển hoặc khu vực ảnh hưởng quốc phòng, an ninh?', t: 'radio', d: 'khong', o: [ [ 'khong', 'Không' ], [ 'co', 'Có' ] ] }
	];

	/** Hội đồng quản trị quyết định (công ty cổ phần tạm ngừng / tiếp tục kinh doanh). */
	function board() {
		return 'tamngung' === S.flow && 'cp' === kind();
	}
	/** Cần đủ thông tin cá nhân của thành viên (để lập Mẫu 6, Mẫu 10) hay chỉ cần tên và vốn. */
	function fullMembers() {
		return ! flow().old || ( 'thaydoi' === S.flow && ( D( 'c.hl' ) || ( D( 'c.von' ) && '2tv' === kind() ) ) );
	}

	function fields( fs ) {
		return '<div class="shs-grid">' + fs.map( function ( f ) {
			return f.h3 ? '<h3 class="shs-w6">' + esc( f.h3 ) + '</h3>' : f.note ? '<p class="shs-note shs-w6">' + esc( f.note ) + '</p>' : input( f, f.d && undefined === S.d[ f.k ] ? f.d : D( f.k ), '' );
		} ).join( '' ) + '</div>';
	}
	function rowFields( name, i, fs ) {
		var it = list( name )[ i ];
		return '<div class="shs-grid">' + fs.map( function ( f ) {
			return f.h3 ? '<h4 class="shs-w6">' + esc( f.h3 ) + '</h4>' : input( f, undefined === it[ f.k ] ? f.d || '' : it[ f.k ], 'data-l="' + name + '" data-i="' + i + '" ' );
		} ).join( '' ) + '</div>';
	}
	function people( name, title, note ) {
		var l = list( name );
		while ( l.length < 2 ) {
			l.push( {} );
		}
		return '<h3>' + esc( title ) + '</h3><p class="shs-note">' + esc( note ) + '</p>' + l.map( function ( m, i ) {
			return '<div class="shs-person"><div class="shs-person__h"><strong>' + ( i + 1 ) + '. ' + esc( m.hoten || 'Thành viên' ) + '</strong>' + ( l.length > 2 ? del( name, i ) : '' ) + '</div>' + rowFields( name, i, personF( '', null, { noContact: 1 } ) ) + '</div>';
		} ).join( '' ) + '<button type="button" class="shs-add" data-act="add" data-l="' + name + '">+ Thêm người</button>';
	}
	function del( name, i ) {
		return '<button type="button" class="shs-del" data-act="del" data-l="' + name + '" data-i="' + i + '">Xóa</button>';
	}
	function minMembers() {
		return board() || 'cp' === kind() ? 3 : 2;
	}
	function members( full ) {
		var cp = 'cp' === kind(), l = list( 'tv' ), min = minMembers(), b = board(), h = '';
		while ( l.length < min ) {
			l.push( {} );
		}
		if ( ! flow().old ) {
			h += '<p class="shs-note">' + ( cp ? 'Tối thiểu 03 cổ đông sáng lập là cá nhân Việt Nam. Vốn điều lệ = tổng số cổ phần × mệnh giá.' : 'Từ 02 đến 50 thành viên là cá nhân Việt Nam. Vốn điều lệ = tổng phần vốn góp của các thành viên.' ) + '</p>';
			if ( cp ) {
				h += fields( [ { k: 'menhgia', l: 'Mệnh giá cổ phần (VNĐ)', t: 'money', d: '10.000', req: 1 } ] );
			}
		}
		h += l.map( function ( m, i ) {
			var own = b ? [] : [ cp ? { k: 'cp', l: 'Số cổ phần', t: 'money', req: 1 } : { k: 'von', l: 'Phần vốn góp' + ( flow().old && D( 'c.von' ) ? ' sau thay đổi' : '' ) + ' (VNĐ)', t: 'money', req: 1 } ];
			return '<div class="shs-person"><div class="shs-person__h"><strong>' + ( i + 1 ) + '. ' + esc( m.hoten || ( cp ? 'Cổ đông' : 'Thành viên' ) ) + '</strong><em data-tyle="' + i + '"></em>' + ( l.length > min ? del( 'tv', i ) : '' ) + '</div>'
				+ rowFields( 'tv', i, ( full ? personF( '', function ( k ) {
					return m[ k ];
				}, { tt: ! flow().old } ) : [ { k: 'hoten', l: 'Họ và tên', req: 1 } ] ).concat( own ) ) + '</div>';
		} ).join( '' );
		return h + '<button type="button" class="shs-add" data-act="add" data-l="tv">+ Thêm ' + ( b ? 'thành viên' : cp ? 'cổ đông' : 'thành viên' ) + '</button>' + ( b ? '' : '<p class="shs-total" id="shs-total" aria-live="polite"></p>' );
	}
	function trades( name, note, main ) {
		var l = list( name );
		return '<p class="shs-note">' + esc( note ) + '</p><div class="shs-pick"><label for="shs-q-' + name + '">Tìm theo tên hoặc mã ngành (Quyết định 36/2025/QĐ-TTg)</label><input type="search" id="shs-q-' + name + '" data-q="' + name + '" autocomplete="off" placeholder="VD: bán lẻ, vận tải, 5610"><div class="shs-pick__r" data-r="' + name + '"></div></div>'
			+ ( l.length ? '<ul class="shs-trades">' + l.map( function ( t, i ) {
				return '<li><code>' + esc( t.ma ) + '</code><div><strong>' + esc( t.ten ) + '</strong><input type="text" data-l="' + name + '" data-i="' + i + '" data-k="ct" value="' + esc( t.ct || '' ) + '" placeholder="Chi tiết (nếu có)" aria-label="Chi tiết ngành ' + esc( t.ma ) + '"></div>'
					+ ( main ? '<label class="shs-check"><input type="radio" name="shs-main-' + name + '" data-act="main" data-l="' + name + '" data-i="' + i + '"' + ( t.chinh ? ' checked' : '' ) + '> <span>Ngành chính</span></label>' : '' ) + del( name, i ) + '</li>';
			} ).join( '' ) + '</ul>' : '<p class="shs-empty">Chưa có ngành nào.</p>' );
	}
	function plain( s ) {
		return String( s ).normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /[đĐ]/g, 'd' ).toLowerCase();
	}
	function search( box ) {
		var name = box.getAttribute( 'data-q' ), t = plain( box.value ).trim(), out = root.querySelector( '[data-r="' + name + '"]' );
		if ( ! t ) {
			out.innerHTML = '';
			return;
		}
		var ws = t.split( /\s+/ ), hit = vsic.filter( function ( v ) {
			var s = v[ 0 ] + ' ' + ( v[ 2 ] = v[ 2 ] || plain( v[ 1 ] ) );
			return ws.every( function ( w ) {
				return s.indexOf( w ) >= 0;
			} );
		} );
		out.innerHTML = hit.length ? hit.slice( 0, 30 ).map( function ( v ) {
			return '<button type="button" data-act="pick" data-l="' + name + '" data-ma="' + v[ 0 ] + '"><code>' + v[ 0 ] + '</code> ' + esc( v[ 1 ] ) + '</button>';
		} ).join( '' ) + ( hit.length > 30 ? '<p class="shs-empty">Còn ' + ( hit.length - 30 ) + ' ngành – gõ thêm từ để thu hẹp.</p>' : '' ) : '<p class="shs-empty">' + ( vsic.length ? 'Không thấy ngành phù hợp, thử từ khác.' : 'Đang tải danh mục ngành…' ) + '</p>';
	}

	/* ================= Dữ liệu cho mẫu Word ================= */
	function addrOf( g, p, qg ) {
		var a = { sn: g( p + 'sn' ), xa: g( p + 'xa' ), tinh: g( p + 'tinh' ) };
		a.qg = qg && a.tinh ? 'Việt Nam' : '';
		a.full = [ a.sn, a.xa, a.tinh ].filter( Boolean ).join( ', ' );
		return a;
	}
	function person( g, p ) {
		var o = { hoten: String( g( p + 'hoten' ) || '' ).trim(), ns: dmy( g( p + 'ns' ) ), gt: g( p + 'gt' ), cccd: g( p + 'cccd' ), dt: g( p + 'dt' ), email: g( p + 'email' ), cd: g( p + 'cd' ) };
		o.HOTEN = up( o.hoten );
		o.dt2 = g( p + 'dt2' ) || ( o.hoten ? 'Kinh' : '' );
		o.qt = o.hoten ? 'Việt Nam' : '';
		o.dc = addrOf( g, p + 'dc.', 1 );
		o.tt = g( p + 'ttkhac' ) ? addrOf( g, p + 'tt.', 1 ) : o.dc;
		o.dcll = o.dc.full;
		o.giayto = o.cccd ? 'Số định danh cá nhân: ' + o.cccd : '';
		return o;
	}
	function item( it ) {
		return function ( k ) {
			return undefined === it[ k ] ? '' : it[ k ];
		};
	}
	function rows( name ) {
		return list( name ).map( function ( t, i ) {
			return { stt: i + 1, ma: t.ma, ten: t.ten + ( t.ct ? '\nChi tiết: ' + t.ct : '' ), chinh: t.chinh ? 'X' : '' };
		} );
	}
	function rowsText( name ) {
		return list( name ).map( function ( t ) {
			return '- ' + t.ten + ( t.ct ? ' (chi tiết: ' + t.ct + ')' : '' ) + ' – mã ngành ' + t.ma + ( t.chinh ? ' (ngành chính)' : '' );
		} ).join( '\n' );
	}
	function dept( tinh ) {
		return 'Phòng Đăng ký kinh doanh – Sở Tài chính ' + ( tinh || '' ).replace( /^Tỉnh /, 'tỉnh ' );
	}
	function noinhan() {
		if ( D( 'noinhan' ) ) {
			return D( 'noinhan' );
		}
		var moi = 'thaydoi' === S.flow && D( 'c.dc' );
		return 'hkd' === kind() ? 'Cơ quan đăng ký kinh doanh cấp xã – Ủy ban nhân dân ' + D( 'ts.xa' ) : dept( D( moi ? 'moi.ts.tinh' : 'ts.tinh' ) );
	}
	function data() {
		var k = kind(), f = flow(), x = {}, cp = 'cp' === k;
		x.TEN = up( D( 'ten' ) ).trim();
		if ( 'hkd' === k && x.TEN && 0 !== x.TEN.indexOf( 'HỘ KINH DOANH' ) ) {
			x.TEN = 'HỘ KINH DOANH ' + x.TEN;
		}
		x.ten_nn = up( D( 'ten_nn' ) );
		x.ten_vt = up( D( 'ten_vt' ) );
		x.ts = addrOf( D, 'ts.' );
		[ 'dt', 'fax', 'email', 'web' ].forEach( function ( q ) {
			x.ts[ q ] = D( 'ts.' + q );
		} );
		x.khu = {};
		x.khu[ D( 'khu' ) || 'none' ] = 1;
		x.datbien = { co: 'co' === D( 'datbien' ), khong: 'co' !== D( 'datbien' ) };
		x.nk = parts( D( 'ngayky' ) || iso( new Date() ) );
		x.noi_ky = ( D( 'ts.tinh' ) || '' ).replace( /^Thành phố Hồ Chí Minh$/, 'TP. Hồ Chí Minh' ).replace( /^(Thành phố|Tỉnh) /, '' );
		x.noinhan = noinhan();
		x.mst = D( 'mst' );
		x.so_vb = D( 'so_vb' );
		x.so_qd = D( 'so_qd' );
		x.nganh = rows( 'nganh' );

		// Con người
		var tv = list( 'tv' ).map( function ( m, i ) {
			var p = person( item( m ), '' );
			p.stt = i + 1;
			p._cp = num( m.cp );
			p._von = cp ? p._cp * num( D( 'menhgia' ) || '10.000' ) : num( m.von );
			return p;
		} );
		x.csh = person( D, 'csh.' );
		var la = D( 'dd.la' );
		if ( ! f.old && 'csh' === la ) {
			x.dd = person( D, 'csh.' );
		} else if ( ! f.old && /^tv\d+$/.test( la ) ) {
			x.dd = person( item( list( 'tv' )[ +la.slice( 2 ) ] || {} ), '' );
		} else {
			x.dd = person( D, 'dd.' );
		}
		x.dd.cd = D( 'dd.cd' );
		if ( f.old && ! D( 'csh.khac' ) ) {
			x.csh = x.dd;
		}
		x.gd = D( 'gd.la' ) ? person( D, 'gd.' ) : x.dd;
		x.kt = D( 'kt.co' ) ? person( D, 'kt.' ) : {};
		x.uq = person( D, 'uq.' );
		x.hgd = 'gd' === D( 'hkdloai' ) ? list( 'hgd' ).map( function ( m, i ) {
			var p = person( item( m ), '' );
			p.stt = i + 1;
			return p;
		} ) : [];
		x.hkd = { cn: 'gd' !== D( 'hkdloai' ), gd: 'gd' === D( 'hkdloai' ) };
		x.khongtruso = D( 'khongtruso' );

		// Vốn
		var sum = tv.reduce( function ( s, m ) {
			return s + m._von;
		}, 0 );
		var von = ! f.old ? ( '2tv' === k || cp ? sum : num( D( 'von' ) ) ) : ( '2tv' === k ? sum : num( D( 'von' ) ) );
		var mg = num( D( 'menhgia' ) || '10.000' );
		x._von = von;
		x.von = fmt( von );
		x.von_chu = words( von );
		x.menhgia = cp ? fmt( mg ) : ' ';
		x.socp = cp ? fmt( Math.floor( von / mg ) ) : ' ';
		x.von_cp = cp ? x.von : ' ';
		x.tl_cp = cp ? '100' : ' ';
		x.taisan = 'Đồng Việt Nam';
		x.cu = { von: fmt( num( D( 'cu.von' ) ) ), von_chu: words( num( D( 'cu.von' ) ) ) };
		tv.forEach( function ( m ) {
			m.von = fmt( m._von );
			m.cp = fmt( m._cp );
			m.tyle = pct( m._von, sum );
			m.taisan = m._von ? 'Đồng Việt Nam: ' + m.von : '';
			m.han = f.old ? ( D( 'c.von' ) ? dmy( D( 'moi.ngayvon' ) ) : '' ) : '90 ngày kể từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp';
		} );
		x.tv = tv;

		// Chủ sở hữu hưởng lợi: từ 25% vốn / cổ phần biểu quyết; không có ai thì khai người quản lý.
		var hl = '1tv' === k ? [ Object.assign( {}, x.csh, { v: '100' } ) ] : tv.filter( function ( m ) {
			return sum && m._von / sum >= 0.25;
		} ).map( function ( m ) {
			return Object.assign( {}, m, { v: cp ? '' : m.tyle, b: cp ? m.tyle : '' } );
		} );
		if ( ! hl.length ) {
			hl = [ Object.assign( {}, x.dd, { ql: x.dd.cd || 'Người đại diện theo pháp luật' } ) ];
		}
		hl.forEach( function ( m, i ) {
			m.stt = i + 1;
		} );
		x.hl = hl;

		// Thuế, bảo hiểm
		x.laodong = D( 'laodong' );
		x.vat = {};
		x.vat[ D( 'vat' ) || 'kt' ] = 1;
		x.bhxh = {};
		x.bhxh[ D( 'bhxh' ) || '1' ] = 1;

		// Uỷ quyền
		x.uq.viec = { thaydoi: 'thủ tục đăng ký, thông báo thay đổi nội dung đăng ký doanh nghiệp', tamngung: 'thủ tục ' + ( 'tiep' === D( 'tnloai' ) ? 'thông báo tiếp tục kinh doanh trước thời hạn' : 'thông báo tạm ngừng kinh doanh' ), giaithe: 'thủ tục giải thể doanh nghiệp', hkd: 'thủ tục đăng ký hộ kinh doanh' }[ S.flow ] || 'thủ tục đăng ký thành lập doanh nghiệp';
		x.uq.tucach = 'hkd' === k ? 'chủ hộ kinh doanh của ' + x.TEN : 'người đại diện theo pháp luật của ' + x.TEN + ( x.mst ? ', mã số doanh nghiệp ' + x.mst : '' );

		if ( f.old ) {
			change( x, k );
		}
		return x;
	}
	/** Nội dung mẫu 12, 27, 30 + quyết định, biên bản. */
	function change( x, k ) {
		var m = x.moi = { TEN: up( D( 'moi.ten' ) ), ten_nn: up( D( 'moi.ten_nn' ) ), ten_vt: up( D( 'moi.ten_vt' ) ), ts: addrOf( D, 'moi.ts.' ), dt: D( 'moi.dt' ), email: D( 'moi.email' ), dcthue: D( 'moi.dcthue' ), ngayvon: dmy( D( 'moi.ngayvon' ) ), htvon: D( 'moi.htvon' ), capnhat: D( 'moi.capnhat' ), gxn: D( 'moi.gxn' ) };
		var td = 'thaydoi' === S.flow, tam = 'tiep' !== D( 'tnloai' ), c = x.c = {}, n = [], who = '1tv' === k ? 'Chủ sở hữu' : board() ? 'Hội đồng quản trị' : 'cp' === k ? 'Đại hội đồng cổ đông' : 'Hội đồng thành viên';
		[ 'ten', 'dc', 'von', 'nganh', 'hl', 'capnhat' ].forEach( function ( q ) {
			c[ q ] = td && !! D( 'c.' + q );
		} );
		c.giamvon = c.von && x._von < num( D( 'cu.von' ) );
		c.dstv = c.von && '2tv' === k;
		x.la_cp = 'cp' === k;
		x.them = rows( 'them' );
		x.bo = rows( 'bo' );
		x.tn1 = tam ? parts( D( 'tn1' ) ) : {};
		x.tn2 = tam ? parts( D( 'tn2' ) ) : {};
		x.lydo_tn = tam ? D( 'lydo_tn' ) : '';
		x.tt1 = tam ? {} : parts( D( 'tt1' ) );
		x.lydo_tt = tam ? '' : D( 'lydo_tt' );

		if ( c.ten ) {
			n.push( { td: 'Thay đổi tên doanh nghiệp', nd: 'Tên hiện tại: ' + x.TEN + '\nTên sau khi thay đổi: ' + m.TEN + ( m.ten_nn ? '\nTên tiếng nước ngoài: ' + m.ten_nn : '' ) + ( m.ten_vt ? '\nTên viết tắt: ' + m.ten_vt : '' ) } );
		}
		if ( c.dc ) {
			n.push( { td: 'Thay đổi địa chỉ trụ sở chính', nd: 'Địa chỉ hiện tại: ' + x.ts.full + '\nĐịa chỉ sau khi thay đổi: ' + m.ts.full } );
		}
		if ( c.von ) {
			n.push( { td: 'Thay đổi vốn điều lệ', nd: 'Vốn điều lệ đã đăng ký: ' + x.cu.von + ' đồng (' + x.cu.von_chu + ')\nVốn điều lệ sau khi thay đổi: ' + x.von + ' đồng (' + x.von_chu + ')\nThời điểm thay đổi: ' + m.ngayvon + '\nHình thức: ' + m.htvon + ( '2tv' === k ? '\nPhần vốn góp sau khi thay đổi:\n' + x.tv.map( function ( t ) {
				return '- ' + t.hoten + ': ' + t.von + ' đồng, tỷ lệ ' + t.tyle + '%';
			} ).join( '\n' ) : '' ) } );
		}
		if ( c.nganh ) {
			n.push( { td: 'Thay đổi ngành, nghề kinh doanh', nd: ( x.them.length ? 'Bổ sung ngành, nghề:\n' + rowsText( 'them' ) : '' ) + ( x.them.length && x.bo.length ? '\n' : '' ) + ( x.bo.length ? 'Bỏ ngành, nghề:\n' + rowsText( 'bo' ) : '' ) } );
		}
		if ( c.capnhat ) {
			n.push( { td: 'Cập nhật, bổ sung thông tin đăng ký doanh nghiệp', nd: m.capnhat } );
		}
		if ( c.hl ) {
			n.push( { td: 'Kê khai thông tin chủ sở hữu hưởng lợi', nd: 'Thông qua việc kê khai chủ sở hữu hưởng lợi của doanh nghiệp theo Mẫu số 10 gửi cơ quan đăng ký kinh doanh.' } );
		}
		if ( 'tamngung' === S.flow ) {
			n.push( tam ? { td: 'Tạm ngừng kinh doanh', nd: 'Công ty tạm ngừng kinh doanh từ ngày ' + x.tn1.full + ' đến hết ngày ' + x.tn2.full + '.\nLý do: ' + x.lydo_tn } : { td: 'Tiếp tục kinh doanh trước thời hạn', nd: 'Công ty tiếp tục kinh doanh từ ngày ' + x.tt1.full + '.\nLý do: ' + x.lydo_tt } );
			if ( tam ) {
				n.push( { td: 'Trách nhiệm trong thời gian tạm ngừng', nd: 'Công ty nộp đủ số thuế, bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp còn nợ; tiếp tục thanh toán các khoản nợ, hoàn thành việc thực hiện hợp đồng đã ký với khách hàng và người lao động, trừ trường hợp có thỏa thuận khác.' } );
			}
		}
		if ( 'giaithe' === S.flow ) {
			n.push( { td: 'Giải thể doanh nghiệp', nd: 'Giải thể ' + x.TEN + ', mã số doanh nghiệp ' + x.mst + ', địa chỉ trụ sở chính: ' + x.ts.full + '.\nLý do giải thể: ' + D( 'gt.lydo' ) } );
			n.push( { td: 'Thời hạn, thủ tục thanh lý hợp đồng và thanh toán các khoản nợ', nd: ( D( 'gt.no' ) || 'Đến thời điểm ký văn bản này, Công ty không còn khoản nợ và nghĩa vụ tài sản nào chưa thanh toán.' ) + '\nViệc thanh lý hợp đồng, thanh toán các khoản nợ (nếu có) hoàn thành trước ngày ' + dmy( D( 'gt.han' ) ) + ', không quá 06 tháng kể từ ngày thông qua văn bản này.\nThứ tự thanh toán: nợ lương, trợ cấp thôi việc, bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp và quyền lợi khác của người lao động; nợ thuế; các khoản nợ khác.' } );
			n.push( { td: 'Phương án xử lý nghĩa vụ phát sinh từ hợp đồng lao động', nd: D( 'gt.ld' ) || 'Công ty không còn sử dụng lao động, không có nghĩa vụ phát sinh từ hợp đồng lao động.' } );
			n.push( { td: 'Tổ chức thanh lý tài sản', nd: who + ' trực tiếp tổ chức thanh lý tài sản của Công ty.' } );
		}
		n.forEach( function ( q, i ) {
			q.stt = i + 1;
		} );
		var dieu = n.slice();
		if ( c.ten || c.dc || c.von || c.nganh ) {
			dieu.push( { td: 'Sửa đổi Điều lệ', nd: 'Sửa đổi, bổ sung các nội dung tương ứng trong Điều lệ Công ty theo những thay đổi nêu trên.' } );
		}
		dieu.push( { td: 'Tổ chức thực hiện', nd: 'Giao ' + ( x.dd.hoten || 'người đại diện theo pháp luật' ) + ' – người đại diện theo pháp luật của Công ty thực hiện các thủ tục với cơ quan đăng ký kinh doanh theo quy định của pháp luật.' } );
		dieu.push( { td: 'Hiệu lực', nd: 'Văn bản này có hiệu lực kể từ ngày ký. Các cá nhân, bộ phận có liên quan chịu trách nhiệm thi hành.' } );
		x.qd = {
			loai: '1tv' === k ? 'QUYẾT ĐỊNH' : 'NGHỊ QUYẾT', vv: 'Về việc ' + { thaydoi: 'thay đổi nội dung đăng ký doanh nghiệp', giaithe: 'giải thể doanh nghiệp', tamngung: tam ? 'tạm ngừng kinh doanh' : 'tiếp tục kinh doanh trước thời hạn' }[ S.flow ],
			coquan: '1tv' === k ? 'CHỦ SỞ HỮU CÔNG TY' : up( who ), dong: '1tv' === k ? 'QUYẾT ĐỊNH:' : 'QUYẾT NGHỊ:', hop: who, HOP: up( who ), bienban: '1tv' !== k,
			nguoiky: '1tv' === k ? 'CHỦ SỞ HỮU' : board() ? 'CHỦ TỊCH HỘI ĐỒNG QUẢN TRỊ' : 'cp' === k ? 'TM. ĐẠI HỘI ĐỒNG CỔ ĐÔNG\u00a0– CHỦ TỌA' : 'CHỦ TỊCH HỘI ĐỒNG THÀNH VIÊN', ten: '1tv' === k ? x.csh.hoten : D( 'hop.chutoa' ), nd_hop: n, dieu: dieu
		};
		dieu.forEach( function ( q, i ) {
			dieu[ i ] = Object.assign( {}, q, { stt: i + 1 } );
		} );
		var b = board();
		x.hop = {
			chutoa: D( 'hop.chutoa' ), thuky: D( 'hop.thuky' ), cotvon: b ? 'Số phiếu biểu quyết' : 'cp' === k ? 'Số cổ phần' : 'Phần vốn góp (VNĐ)',
			donvi: b ? 'số thành viên Hội đồng quản trị' : 'cp' === k ? 'tổng số phiếu biểu quyết' : 'vốn điều lệ', nguoi: b || 'cp' !== k ? 'Số thành viên' : 'Số cổ đông',
			ds: x.tv.map( function ( t, i, all ) {
				return { stt: i + 1, hoten: t.hoten, von: b ? '1' : 'cp' === k ? t.cp : t.von, tyle: b ? pct( 1, all.length ) : t.tyle };
			} )
		};
	}

	/** Danh sách văn bản: [file mẫu, tên hiển thị, tên file tải về, ngày riêng?]. */
	function docs() {
		var k = kind(), a = [], uq = 'hkd' === k ? 'Chủ hộ ủy quyền' : 'Người đại diện ủy quyền';
		if ( 'hkd' === S.flow ) {
			a.push( [ 'mau-01-hkd', 'Giấy đề nghị đăng ký hộ kinh doanh', 'Mẫu số 1 · Phụ lục II · TT 68/2025/TT-BTC' ] );
		} else if ( ! flow().old ) {
			a.push( [ { '1tv': 'mau-02', '2tv': 'mau-03', cp: 'mau-04' }[ k ], 'Giấy đề nghị đăng ký doanh nghiệp', 'Mẫu số ' + { '1tv': 2, '2tv': 3, cp: 4 }[ k ] + ' · TT 121/2026/TT-BTC' ] );
			a.push( [ 'dieu-le-' + k, 'Điều lệ công ty', 'Soạn theo Luật Doanh nghiệp' ] );
			if ( '1tv' !== k ) {
				a.push( [ 'cp' === k ? 'mau-07' : 'mau-06', 'cp' === k ? 'Danh sách cổ đông sáng lập' : 'Danh sách thành viên', 'Mẫu số ' + ( 'cp' === k ? 7 : 6 ) + ' · TT 68/2025/TT-BTC' ] );
			}
			a.push( [ 'mau-10', 'Danh sách chủ sở hữu hưởng lợi', 'Mẫu số 10 · TT 121/2026/TT-BTC' ] );
		} else {
			if ( 'thaydoi' === S.flow ) {
				a.push( [ 'mau-12', 'Giấy đề nghị / Thông báo thay đổi nội dung đăng ký doanh nghiệp', 'Mẫu số 12 · TT 121/2026/TT-BTC' ] );
				if ( D( 'c.von' ) && '2tv' === k ) {
					a.push( [ 'mau-06', 'Danh sách thành viên', 'Mẫu số 6 · TT 68/2025/TT-BTC' ] );
				}
				if ( D( 'c.hl' ) ) {
					a.push( [ 'mau-10', 'Danh sách chủ sở hữu hưởng lợi', 'Mẫu số 10 · TT 121/2026/TT-BTC' ] );
				}
			}
			a.push( [ 'quyet-dinh', '1tv' === k ? 'Quyết định của chủ sở hữu' : 'Nghị quyết của ' + ( board() ? 'Hội đồng quản trị' : 'cp' === k ? 'Đại hội đồng cổ đông' : 'Hội đồng thành viên' ), 'Văn bản nội bộ', 1 ] );
			if ( '1tv' !== k ) {
				a.push( [ 'bien-ban-hop', 'Biên bản họp', 'Văn bản nội bộ', 1 ] );
			}
			if ( 'tamngung' === S.flow ) {
				a.unshift( [ 'mau-27', 'Thông báo tạm ngừng / tiếp tục kinh doanh', 'Mẫu số 27 · TT 121/2026/TT-BTC' ] );
			}
			if ( 'giaithe' === S.flow ) {
				a.push( [ 'mau-30', 'Thông báo về việc giải thể doanh nghiệp', 'Mẫu số 30 · TT 121/2026/TT-BTC · nộp sau khi đã trả hết nợ' ] );
			}
		}
		if ( D( 'uq.co' ) ) {
			a.push( [ 'uy-quyen', 'Văn bản ủy quyền', uq + ' nộp hồ sơ, nhận kết quả' ] );
		}
		return a;
	}

	/* ================= Kiểm tra ================= */
	function stepFields( id ) {
		var div = document.createElement( 'div' ), miss = [];
		div.innerHTML = 'xong' === id ? '' : STEP[ id ].html ? STEP[ id ].html() : fields( STEP[ id ].f() );
		div.querySelectorAll( '.shs-f > label > b' ).forEach( function ( b ) {
			var el = b.closest( '.shs-f' ).querySelector( 'input,select,textarea' ), i = el.getAttribute( 'data-i' );
			if ( ! el.value.trim() ) {
				miss.push( ( null !== i ? 'Người thứ ' + ( +i + 1 ) + ': ' : '' ) + b.parentNode.firstChild.textContent.trim() );
			}
		} );
		return miss;
	}
	function warnings() {
		var w = [], k = kind(), x = data(), f = flow();
		function chk( p, who ) {
			if ( p && p.cccd && ! /^\d{12}$/.test( p.cccd ) ) {
				w.push( who + ': số định danh cá nhân phải đủ 12 số.' );
			}
			var a = p && p.ns ? p.ns.split( '/' ) : null, t = new Date();
			if ( a && new Date( +a[ 2 ] + 18, +a[ 1 ] - 1, +a[ 0 ] ) > t && who !== 'Thành viên hộ gia đình' ) {
				w.push( who + ': chưa đủ 18 tuổi, cần kiểm tra lại ngày sinh.' );
			}
		}
		chk( x.dd, 'hkd' === k ? 'Chủ hộ' : 'Người đại diện' );
		if ( '1tv' === k && x.csh.cccd !== x.dd.cccd ) {
			chk( x.csh, 'Chủ sở hữu' );
		}
		if ( D( 'uq.co' ) ) {
			chk( x.uq, 'Người được ủy quyền' );
		}
		if ( fullMembers() && ( '2tv' === k || 'cp' === k ) ) {
			var seen = {};
			x.tv.forEach( function ( m ) {
				if ( m.cccd !== x.dd.cccd ) {
					chk( m, m.hoten || 'Thành viên' );
				}
				if ( m.cccd && seen[ m.cccd ] ) {
					w.push( 'Hai người có cùng số định danh ' + m.cccd + '.' );
				}
				seen[ m.cccd ] = 1;
			} );
		}
		if ( ! f.old && x.TEN ) {
			if ( ( '1tv' === k || '2tv' === k ) && ! /CÔNG TY (TNHH|TRÁCH NHIỆM HỮU HẠN)/.test( x.TEN ) ) {
				w.push( 'Tên công ty phải có “Công ty TNHH” hoặc “Công ty trách nhiệm hữu hạn”.' );
			}
			if ( 'cp' === k && ! /CÔNG TY (CP|CỔ PHẦN)/.test( x.TEN ) ) {
				w.push( 'Tên công ty phải có “Công ty cổ phần” hoặc “Công ty CP”.' );
			}
		}
		if ( ! f.old && 1 !== list( 'nganh' ).filter( function ( t ) {
			return t.chinh;
		} ).length ) {
			w.push( list( 'nganh' ).length ? 'Chưa chọn ngành, nghề kinh doanh chính.' : 'Chưa có ngành, nghề kinh doanh.' );
		}
		if ( D( 'mst' ) && f.old && ! /^\d{10}$/.test( D( 'mst' ) ) ) {
			w.push( 'Mã số doanh nghiệp phải có 10 số.' );
		}
		if ( 'thaydoi' === S.flow ) {
			if ( ! docsPicked() ) {
				w.push( 'Chưa chọn nội dung thay đổi.' );
			}
			if ( D( 'c.nganh' ) && ! list( 'them' ).length && ! list( 'bo' ).length ) {
				w.push( 'Chưa thêm hoặc bỏ ngành nghề nào.' );
			}
			if ( D( 'c.von' ) && x._von && x.von === x.cu.von ) {
				w.push( 'Vốn sau thay đổi đang bằng vốn đã đăng ký.' );
			}
			if ( D( 'c.von' ) && x._von && x._von < num( D( 'cu.von' ) ) ) {
				w.push( 'Giảm vốn có điều kiện riêng và cần thêm giấy tờ (cam kết thanh toán đủ nợ, báo cáo tài chính…) – nên nhờ chuyên viên kiểm tra.' );
			}
		}
		if ( 'tamngung' === S.flow && 'tiep' !== D( 'tnloai' ) && D( 'tn1' ) && D( 'tn2' ) ) {
			var a = new Date( D( 'tn1' ) + 'T00:00' ), b = new Date( D( 'tn2' ) + 'T00:00' ), y = new Date( a );
			y.setFullYear( y.getFullYear() + 1 );
			if ( b <= a ) {
				w.push( 'Ngày kết thúc tạm ngừng phải sau ngày bắt đầu.' );
			} else if ( b >= y ) {
				w.push( 'Mỗi lần tạm ngừng không quá 12 tháng (đến hết ngày ' + dmy( iso( new Date( y - 864e5 ) ) ) + ').' );
			}
			var t = new Date(), left = 3;
			while ( left ) {
				t.setDate( t.getDate() + 1 );
				left -= t.getDay() % 6 ? 1 : 0;
			}
			if ( D( 'tn1' ) < iso( t ) ) {
				w.push( 'Phải gửi thông báo trước ngày tạm ngừng ít nhất 03 ngày làm việc: nên chọn từ ' + dmy( iso( t ) ) + ' trở đi (chưa tính ngày lễ).' );
			}
		}
		if ( 'giaithe' === S.flow && D( 'gt.han' ) && D( 'qd.ngay' ) ) {
			var g = new Date( D( 'qd.ngay' ) + 'T00:00' );
			g.setMonth( g.getMonth() + 6 );
			if ( D( 'gt.han' ) > iso( g ) ) {
				w.push( 'Thời hạn thanh lý, trả nợ không được quá 06 tháng kể từ ngày ký quyết định.' );
			}
		}
		return w;
	}
	function docsPicked() {
		return [ 'ten', 'dc', 'von', 'nganh', 'hl', 'capnhat' ].some( function ( q ) {
			return D( 'c.' + q );
		} );
	}

	/* ================= Giao diện ================= */
	function label( id ) {
		var l = STEP[ id ].l;
		return 'function' === typeof l ? l() : l;
	}
	function finish() {
		var miss = [], w = warnings(), a = docs();
		flow().steps.forEach( function ( id, i ) {
			var m = stepFields( id );
			if ( m.length ) {
				miss.push( '<li><button type="button" data-act="go" data-i="' + i + '">' + esc( label( id ) ) + '</button>: ' + esc( m.slice( 0, 6 ).join( ', ' ) ) + ( m.length > 6 ? ' và ' + ( m.length - 6 ) + ' mục khác' : '' ) + '</li>' );
			}
		} );
		var h = miss.length || w.length ? '<div class="shs-check-box is-warn"><strong>Cần xem lại trước khi nộp</strong><ul>' + miss.join( '' ) + w.map( function ( t ) {
			return '<li>' + esc( t ) + '</li>';
		} ).join( '' ) + '</ul><p>Vẫn tải được: chỗ thiếu để dòng chấm cho bạn điền tay.</p></div>' : '<div class="shs-check-box"><strong>Đã điền đủ thông tin bắt buộc.</strong></div>';
		h += fields( [ { k: 'noinhan', l: 'Nơi nhận hồ sơ (Kính gửi)', w: 6, ph: noinhan(), h: 'Để trống thì dùng tên gợi ý.' }, { k: 'ngayky', l: 'Ngày ký hồ sơ', t: 'date', d: iso( new Date() ) } ] );
		h += '<h3>Bộ hồ sơ gồm ' + a.length + ' văn bản</h3><ul class="shs-docs">' + a.map( function ( d, i ) {
			return '<li><span class="shs-docs__ic" aria-hidden="true">W</span><div><strong>' + esc( d[ 1 ] ) + '</strong><small>' + esc( d[ 2 ] ) + '</small></div><button type="button" data-act="one" data-i="' + i + '">Tải</button></li>';
		} ).join( '' ) + '</ul><p class="shs-msg" id="shs-msg" role="status"></p><div class="shs-end"><button type="button" class="button sgd-btn" data-act="all">Tải trọn bộ hồ sơ (.zip)</button>'
			+ '<a class="button sgd-btn is-outline" href="#dang-ky" data-sgd-package="' + esc( 'Kiểm tra và nộp hộ hồ sơ – ' + flow().name ) + '">Nhờ chuyên viên kiểm tra, nộp hộ</a></div>'
			+ '<p class="shs-note">Đọc lại toàn bộ văn bản trước khi ký. Điều lệ, quyết định, biên bản là mẫu tham khảo: biên bản ghi sẵn 100% dự họp và tán thành, hãy sửa theo thực tế cuộc họp. Riêng thành lập, nơi nhận có thể yêu cầu thêm giấy tờ với ngành nghề có điều kiện.</p>';
		return h;
	}
	function home() {
		var groups = {}, h = '';
		Object.keys( FLOWS ).forEach( function ( k ) {
			( groups[ FLOWS[ k ].group ] = groups[ FLOWS[ k ].group ] || [] ).push( k );
		} );
		Object.keys( groups ).forEach( function ( g ) {
			h += '<h2 class="shs-gh">' + esc( g ) + '</h2><div class="shs-cards">' + groups[ g ].map( function ( k ) {
				return '<button type="button" class="shs-card" data-act="flow" data-f="' + k + '"><span class="shs-card__ic" aria-hidden="true">' + FLOWS[ k ].icon + '</span><span><strong>' + esc( FLOWS[ k ].name ) + '</strong><small>' + esc( FLOWS[ k ].docs ) + '</small></span></button>';
			} ).join( '' ) + '</div>';
		} );
		return h + privacy();
	}
	function privacy() {
		return '<p class="shs-priv">Thông tin bạn nhập chỉ lưu trên trình duyệt này, không gửi về máy chủ. Dùng máy chung thì xóa sau khi xong. <button type="button" data-act="wipe">Xóa dữ liệu đã nhập</button></p>';
	}
	function render( scroll ) {
		if ( ! window.sgdDocx || ! window.sgdDocx.supported ) {
			root.innerHTML = '<div class="shs-check-box is-warn"><strong>Trình duyệt này quá cũ</strong><p>Hãy cập nhật hoặc dùng Chrome, Edge, Cốc Cốc, Safari 16.4 trở lên để soạn hồ sơ.</p></div>';
			return;
		}
		if ( ! S.flow ) {
			root.innerHTML = home();
		} else {
			var f = flow(), id = f.steps[ S.step = Math.min( S.step, f.steps.length - 1 ) ], last = S.step === f.steps.length - 1;
			root.innerHTML = '<div class="shs-top"><button type="button" data-act="home">‹ Chọn thủ tục khác</button><strong>' + esc( f.name ) + '</strong></div>'
				+ '<ol class="shs-steps">' + f.steps.map( function ( s, i ) {
					return '<li class="' + ( i === S.step ? 'is-on' : i < S.step ? 'is-done' : '' ) + '"><button type="button" data-act="go" data-i="' + i + '"' + ( i === S.step ? ' aria-current="step"' : '' ) + '><i>' + ( i + 1 ) + '</i><span>' + esc( label( s ) ) + '</span></button></li>';
				} ).join( '' ) + '</ol><div class="shs-body"><h2 tabindex="-1">' + esc( label( id ) ) + '</h2>' + ( STEP[ id ].html ? STEP[ id ].html() : fields( STEP[ id ].f() ) )
				+ '</div><div class="shs-nav">' + ( S.step ? '<button type="button" class="button sgd-btn is-outline" data-act="prev">Quay lại</button>' : '<span></span>' ) + ( last ? '' : '<button type="button" class="button sgd-btn" data-act="next">Tiếp tục</button>' ) + '</div>'
				+ '<datalist id="shs-tinh">' + TINH.map( function ( t ) {
					return '<option value="' + t + '">';
				} ).join( '' ) + '</datalist>' + privacy();
			totals();
			var on = root.querySelector( '.shs-steps .is-on' );   // điện thoại: đưa bước đang làm vào giữa dải
			on.parentNode.scrollLeft = on.offsetLeft - on.parentNode.offsetLeft - ( on.parentNode.clientWidth - on.offsetWidth ) / 2;
		}
		save();
		if ( scroll ) {
			var y = root.getBoundingClientRect().top + window.pageYOffset - 110, h2 = root.querySelector( '.shs-body h2' );
			window.scrollTo( { top: Math.max( 0, y ), behavior: 'auto' } );
			if ( h2 ) {
				h2.focus( { preventScroll: true } );
			}
		}
	}
	function totals() {
		var el = document.getElementById( 'shs-total' );
		if ( ! el ) {
			return;
		}
		var x = data(), v = x.tv.reduce( function ( s, m ) {
			return s + m._von;
		}, 0 ), c = x.tv.reduce( function ( s, m ) {
			return s + m._cp;
		}, 0 );
		el.textContent = v ? ( 'cp' === kind() ? 'Tổng: ' + fmt( c ) + ' cổ phần' + ( flow().old ? '' : ' · vốn điều lệ ' + fmt( v ) + ' đồng' ) : 'Tổng vốn điều lệ: ' + fmt( v ) + ' đồng (' + words( v ) + ')' ) : '';
		root.querySelectorAll( '[data-tyle]' ).forEach( function ( e ) {
			var t = x.tv[ +e.getAttribute( 'data-tyle' ) ];
			e.textContent = t && t.tyle ? t.tyle + '%' : '';
		} );
	}

	/* ================= Tải về ================= */
	function make( d, x ) {
		if ( d[ 3 ] && D( 'qd.ngay' ) ) {
			x = Object.assign( {}, x, { nk: parts( D( 'qd.ngay' ) ) } );
		}
		return fetch( BASE + d[ 0 ] + '.docx?v=' + VER ).then( function ( r ) {
			if ( ! r.ok ) {
				throw new Error( 'Không tải được mẫu ' + d[ 0 ] + ' (lỗi ' + r.status + ')' );
			}
			return r.arrayBuffer();
		} ).then( function ( b ) {
			return window.sgdDocx.fill( b, x );
		} );
	}
	function download( blob, name ) {
		var a = document.createElement( 'a' );
		a.href = URL.createObjectURL( blob );
		a.download = name;
		document.body.appendChild( a );
		a.click();
		a.remove();
		setTimeout( function () {
			URL.revokeObjectURL( a.href );
		}, 60000 );
	}
	function run( sel ) {
		var x = data(), a = docs(), pick = null === sel ? a : [ a[ sel ] ], msg = document.getElementById( 'shs-msg' );
		if ( jobs ) {
			return;
		}
		jobs = 1;
		msg.className = 'shs-msg';
		msg.textContent = 'Đang tạo file…';
		Promise.all( pick.map( function ( d ) {
			return make( d, x );
		} ) ).then( function ( out ) {
			var name = function ( d ) {
				return ( '0' + ( a.indexOf( d ) + 1 ) ).slice( -2 ) + '-' + slug( d[ 1 ] ) + '.docx';
			};
			if ( null !== sel ) {
				download( new Blob( [ out[ 0 ] ], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' } ), name( pick[ 0 ] ) );
				return;
			}
			return window.sgdDocx.zip( out.map( function ( b, i ) {
				return { name: name( pick[ i ] ), data: b };
			} ), 'application/zip' ).then( function ( z ) {
				download( z, 'ho-so-' + ( slug( D( 'ten' ) ) || S.flow ) + '.zip' );
			} );
		} ).then( function () {
			msg.textContent = 'Đã tải xong. Mở bằng Word, kiểm tra lại rồi in và ký.';
		} ).catch( function ( e ) {
			msg.className = 'shs-msg is-error';
			msg.textContent = 'Chưa tạo được file: ' + e.message + '. Hãy thử lại hoặc gọi cho chúng tôi.';
		} ).then( function () {
			jobs = 0;
		} );
	}

	/* ================= Sự kiện ================= */
	root.addEventListener( 'input', function ( e ) {
		var t = e.target, k = t.getAttribute( 'data-k' );
		if ( t.hasAttribute( 'data-q' ) ) {
			search( t );
			return;
		}
		if ( ! k ) {
			return;
		}
		if ( t.hasAttribute( 'data-money' ) ) {
			// Giữ vị trí con trỏ khi thêm dấu chấm phân cách.
			var right = t.value.slice( t.selectionEnd ).replace( /\D/g, '' ).length, s = fmt( num( t.value.slice( 0, 20 ) ) ), p = s.length;
			while ( right && p ) {
				p--;
				right -= /\d/.test( s.charAt( p ) ) ? 1 : 0;
			}
			t.value = s;
			t.setSelectionRange( p, p );
			var w = t.parentNode.querySelector( '.shs-words' );
			if ( w ) {
				w.textContent = 'cp' === t.getAttribute( 'data-k' ) ? '' : words( num( s ) );
			}
		}
		var v = 'checkbox' === t.type ? ( t.checked ? 1 : '' ) : 'date' === t.type && t.value && +t.value.slice( 0, 4 ) < 1900 ? '' : t.value, l = t.getAttribute( 'data-l' );
		if ( l ) {
			list( l )[ +t.getAttribute( 'data-i' ) ][ k ] = v;
			totals();
		} else {
			S.d[ k ] = v;
			if ( 'menhgia' === k ) {
				totals();
			}
		}
		save();
	} );
	root.addEventListener( 'change', function ( e ) {
		var id = e.target.id;
		if ( e.target.hasAttribute( 'data-re' ) && 'date' !== e.target.type ) {
			var val = e.target.value;
			render();
			var el = id ? document.getElementById( id ) : root.querySelector( 'input[type="radio"][data-k="' + e.target.getAttribute( 'data-k' ) + '"][value="' + val + '"]' );
			if ( el ) {
				el.focus( { preventScroll: true } );
			}
		}
	} );
	root.addEventListener( 'click', function ( e ) {
		var b = e.target.closest( '[data-act]' );
		if ( ! b ) {
			return;
		}
		var act = b.getAttribute( 'data-act' ), l = b.getAttribute( 'data-l' ), i = +b.getAttribute( 'data-i' );
		if ( 'flow' === act ) {
			S.flow = b.getAttribute( 'data-f' );
			S.step = 0;
			render( true );
		} else if ( 'home' === act ) {
			S.flow = '';
			render( true );
		} else if ( 'go' === act || 'next' === act || 'prev' === act ) {
			S.step = 'go' === act ? i : S.step + ( 'next' === act ? 1 : -1 );
			render( true );
		} else if ( 'add' === act ) {
			list( l ).push( {} );
			render();
			var all = root.querySelectorAll( '[data-l="' + l + '"][data-k="hoten"]' );
			all[ all.length - 1 ].focus();
		} else if ( 'del' === act ) {
			list( l ).splice( i, 1 );
			if ( 'tv' === l && /^tv/.test( D( 'dd.la' ) ) ) {
				var at = +D( 'dd.la' ).slice( 2 );
				S.d[ 'dd.la' ] = at === i ? '' : 'tv' + ( at > i ? at - 1 : at );
			}
			render();
		} else if ( 'main' === act ) {
			list( l ).forEach( function ( t, n ) {
				t.chinh = n === i ? 1 : '';
			} );
			save();
		} else if ( 'pick' === act ) {
			var ma = b.getAttribute( 'data-ma' ), v = vsic.filter( function ( q ) {
				return q[ 0 ] === ma;
			} )[ 0 ];
			if ( ! list( l ).some( function ( t ) {
				return t.ma === ma;
			} ) ) {
				list( l ).push( { ma: ma, ten: v[ 1 ], chinh: 'nganh' === l && ! list( l ).length ? 1 : '' } );
			}
			render();
			root.querySelector( '[data-q="' + l + '"]' ).focus( { preventScroll: true } );
		} else if ( 'one' === act ) {
			run( i );
		} else if ( 'all' === act ) {
			run( null );
		} else if ( 'wipe' === act && window.confirm( 'Xóa toàn bộ thông tin đã nhập trên trình duyệt này?' ) ) {
			S = { flow: '', step: 0, d: {} };
			render( true );
			try {
				localStorage.removeItem( KEY );
			} catch ( err ) {}
		}
	} );

	// Mở thẳng 1 thủ tục từ trang dịch vụ: /soan-ho-so/?thu-tuc=tnhh1
	var q = /[?&]thu-tuc=([a-z0-9]+)/.exec( location.search );
	if ( q && FLOWS[ q[ 1 ] ] && S.flow !== q[ 1 ] ) {
		S.flow = q[ 1 ];
		S.step = 0;
	}
	render();
	fetch( BASE + 'nganh-nghe.json?v=' + VER ).then( function ( r ) {
		return r.json();
	} ).then( function ( j ) {
		vsic = j;
		root.querySelectorAll( '[data-q]' ).forEach( search );
	} ).catch( function () {} );
} )();
