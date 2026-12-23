/**
 * Điền mẫu Word (.docx) ngay trên trình duyệt – không cần thư viện, không gửi dữ liệu đi đâu.
 *
 *  {{a.b}}      giá trị (trống → dòng chấm)      {{a?}}   trống thì để trống       {{x:a}}  ô vuông ☒ / ☐
 *  {{#ds}}      đặt trong 1 ô: lặp cả hàng bảng   {{.a}}   trường của phần tử đang lặp
 *  {{if a}} … {{end}}, {{each ds}} … {{end}}      mỗi lệnh nằm riêng 1 đoạn văn
 */
( function () {
	'use strict';
	var W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main';
	var DOTS = '……………………';

	/* ---------- ZIP ---------- */
	function pipe( bytes, stream ) {
		return new Response( new Blob( [ bytes ] ).stream().pipeThrough( stream ) ).arrayBuffer().then( function ( b ) {
			return new Uint8Array( b );
		} );
	}
	function unzip( buf ) {
		var v = new DataView( buf ), u = new Uint8Array( buf ), i = buf.byteLength - 22, jobs = [], n, p, k;
		while ( i >= 0 && v.getUint32( i, true ) !== 0x06054b50 ) {
			i--;
		}
		if ( i < 0 ) {
			return Promise.reject( new Error( 'File mẫu không hợp lệ' ) );
		}
		n = v.getUint16( i + 10, true );
		p = v.getUint32( i + 16, true );
		for ( k = 0; k < n; k++ ) {
			var method = v.getUint16( p + 10, true ), size = v.getUint32( p + 20, true ), nl = v.getUint16( p + 28, true );
			var off = v.getUint32( p + 42, true ), name = new TextDecoder().decode( u.subarray( p + 46, p + 46 + nl ) );
			var start = off + 30 + v.getUint16( off + 26, true ) + v.getUint16( off + 28, true );
			var data = u.slice( start, start + size );
			jobs.push( ( method ? pipe( data, new DecompressionStream( 'deflate-raw' ) ) : Promise.resolve( data ) ).then( ( function ( nm ) {
				return function ( d ) {
					return { name: nm, data: d };
				};
			} )( name ) ) );
			p += 46 + nl + v.getUint16( p + 30, true ) + v.getUint16( p + 32, true );
		}
		return Promise.all( jobs );
	}
	var table = null;
	function crc32( d ) {
		var c, i, k;
		if ( ! table ) {
			table = [];
			for ( i = 0; i < 256; i++ ) {
				c = i;
				for ( k = 0; k < 8; k++ ) {
					c = c & 1 ? 0xedb88320 ^ ( c >>> 1 ) : c >>> 1;
				}
				table[ i ] = c >>> 0;
			}
		}
		c = 0xffffffff;
		for ( i = 0; i < d.length; i++ ) {
			c = table[ ( c ^ d[ i ] ) & 255 ] ^ ( c >>> 8 );
		}
		return ( c ^ 0xffffffff ) >>> 0;
	}
	function zip( files, type ) {
		return Promise.all( files.map( function ( f ) {
			return pipe( f.data, new CompressionStream( 'deflate-raw' ) );
		} ) ).then( function ( packed ) {
			var parts = [], central = [], off = 0, now = new Date();
			var time = ( now.getHours() << 11 ) | ( now.getMinutes() << 5 ), date = ( ( now.getFullYear() - 1980 ) << 9 ) | ( ( now.getMonth() + 1 ) << 5 ) | now.getDate();
			files.forEach( function ( f, i ) {
				var name = new TextEncoder().encode( f.name ), d = packed[ i ], h = new DataView( new ArrayBuffer( 26 ) );
				h.setUint16( 0, 20, true );
				h.setUint16( 2, 0x0800, true );
				h.setUint16( 4, 8, true );
				h.setUint16( 6, time, true );
				h.setUint16( 8, date, true );
				h.setUint32( 10, crc32( f.data ), true );
				h.setUint32( 14, d.length, true );
				h.setUint32( 18, f.data.length, true );
				h.setUint16( 22, name.length, true );
				parts.push( new Uint8Array( [ 80, 75, 3, 4 ] ), h.buffer, name, d );
				var tail = new DataView( new ArrayBuffer( 14 ) );
				tail.setUint32( 10, off, true );
				central.push( new Uint8Array( [ 80, 75, 1, 2, 20, 0 ] ), h.buffer, tail.buffer.slice( 0, 14 ), name );
				off += 30 + name.length + d.length;
			} );
			var size = central.reduce( function ( s, x ) {
				return s + x.byteLength;
			}, 0 );
			var e = new DataView( new ArrayBuffer( 22 ) );
			e.setUint32( 0, 0x06054b50, true );
			e.setUint16( 8, files.length, true );
			e.setUint16( 10, files.length, true );
			e.setUint32( 12, size, true );
			e.setUint32( 16, off, true );
			return new Blob( parts.concat( central, [ e.buffer ] ), { type: type } );
		} );
	}

	/* ---------- Trường dữ liệu ---------- */
	function get( key, ctx ) {
		var o = '.' === key.charAt( 0 ) ? ctx.item : ctx.root;
		return key.replace( /^\./, '' ).split( '.' ).reduce( function ( a, k ) {
			return null === a || undefined === a ? undefined : a[ k ];
		}, o );
	}
	function value( tag, ctx ) {
		var m = /^x:(.+)$/.exec( tag ), v;
		if ( m ) {
			return ( '1' === m[ 1 ] || ( '0' !== m[ 1 ] && get( m[ 1 ], ctx ) ) ) ? '☒' : '☐';
		}
		if ( '#' === tag.charAt( 0 ) ) {
			return '';
		}
		m = /[?~]$/.exec( tag );
		v = get( tag.replace( /[?~]$/, '' ), ctx );
		v = null === v || undefined === v ? '' : String( v ).replace( /[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g, '' );
		return v || ( m && '~' === m[ 0 ] ? '……' : m || '.' === tag.charAt( 0 ) ? '' : DOTS );
	}
	function own( p, tag ) {
		return Array.prototype.filter.call( p.getElementsByTagNameNS( W, tag ), function ( t ) {
			var a = t.parentNode;
			while ( a && ! ( a.namespaceURI === W && 'p' === a.localName ) ) {
				a = a.parentNode;
			}
			return a === p;
		} );
	}
	function textOf( p ) {
		return own( p, 't' ).map( function ( t ) {
			return t.textContent;
		} ).join( '' );
	}
	/** Thay trường trong 1 đoạn; trường bị Word tách ra nhiều "run" vẫn nhận được. */
	function fillP( p, ctx ) {
		var ts = own( p, 't' ), s = ts.map( function ( t ) {
			return t.textContent;
		} ).join( '' );
		if ( s.indexOf( '{{' ) < 0 ) {
			return;
		}
		var one = /^\s*\{\{([^{}]+)\}\}\s*$/.exec( s ), lines;
		if ( one && ( lines = value( one[ 1 ], ctx ).split( '\n' ) ).length > 1 ) {
			lines.forEach( function ( l ) {
				var c = p.cloneNode( true );
				own( c, 't' ).forEach( function ( t, i ) {
					t.textContent = i ? '' : l;
				} );
				p.parentNode.insertBefore( c, p );
			} );
			p.parentNode.removeChild( p );
			return;
		}
		var owner = [];
		ts.forEach( function ( t, i ) {
			for ( var k = 0; k < t.textContent.length; k++ ) {
				owner.push( i );
			}
		} );
		var out = ts.map( function () {
			return '';
		} ), last = 0, re = /\{\{([^{}]+)\}\}/g, m, k;
		while ( ( m = re.exec( s ) ) ) {
			for ( k = last; k < m.index; k++ ) {
				out[ owner[ k ] ] += s.charAt( k );
			}
			out[ owner[ m.index ] ] += value( m[ 1 ].trim(), ctx ).replace( /\n/g, ' ' );
			last = m.index + m[ 0 ].length;
		}
		for ( k = last; k < s.length; k++ ) {
			out[ owner[ k ] ] += s.charAt( k );
		}
		ts.forEach( function ( t, i ) {
			t.textContent = out[ i ];
			t.setAttributeNS( 'http://www.w3.org/XML/1998/namespace', 'xml:space', 'preserve' );
		} );
	}
	function is( n, name ) {
		return n.namespaceURI === W && n.localName === name;
	}
	function command( n ) {
		var m = is( n, 'p' ) ? /^\s*\{\{(if|each|end)\b\s*([^{}]*)\}\}\s*$/.exec( textOf( n ) ) : null;
		return m ? { op: m[ 1 ], arg: m[ 2 ].trim() } : null;
	}
	function walk( nodes, ctx ) {
		for ( var i = 0; i < nodes.length; i++ ) {
			var n = nodes[ i ], c = 1 === n.nodeType ? command( n ) : null;
			if ( 1 !== n.nodeType ) {
				continue;
			}
			if ( c ) {
				var depth = 1, j = i + 1, d;
				for ( ; j < nodes.length; j++ ) {
					d = 1 === nodes[ j ].nodeType ? command( nodes[ j ] ) : null;
					depth += d ? ( 'end' === d.op ? -1 : 1 ) : 0;
					if ( ! depth ) {
						break;
					}
				}
				if ( 'end' === c.op || depth ) {
					throw new Error( 'Mẫu Word thiếu cặp {{if}} / {{end}}' );
				}
				var body = nodes.slice( i + 1, j ), par = n.parentNode, neg = '!' === c.arg.charAt( 0 );
				if ( 'if' === c.op ) {
					if ( !! get( c.arg.replace( '!', '' ), ctx ) !== neg ) {
						walk( body, ctx );
					} else {
						body.forEach( rm );
					}
				} else {
					( get( c.arg, ctx ) || [] ).forEach( function ( item ) {
						var copy = body.map( function ( b ) {
							return par.insertBefore( b.cloneNode( true ), n );
						} );
						walk( copy, { root: ctx.root, item: item } );
					} );
					body.forEach( rm );
				}
				rm( n );
				rm( nodes[ j ] );
				i = j;
			} else if ( is( n, 'tr' ) ) {
				row( n, ctx );
			} else {
				walk( Array.prototype.slice.call( n.childNodes ), ctx );
				if ( is( n, 'p' ) ) {
					fillP( n, ctx );
				}
			}
		}
	}
	function rm( n ) {
		if ( n.parentNode ) {
			n.parentNode.removeChild( n );
		}
	}
	function row( tr, ctx ) {
		var m = null;
		Array.prototype.some.call( tr.getElementsByTagNameNS( W, 'p' ), function ( p ) {
			m = /\{\{#([^{}]+)\}\}/.exec( textOf( p ) );
			return m;
		} );
		if ( ! m ) {
			walk( Array.prototype.slice.call( tr.childNodes ), ctx );
			return;
		}
		var list = get( m[ 1 ], ctx );
		( list && list.length ? list : [ {} ] ).forEach( function ( item ) {
			var c = tr.parentNode.insertBefore( tr.cloneNode( true ), tr );
			walk( Array.prototype.slice.call( c.childNodes ), { root: ctx.root, item: item } );
		} );
		rm( tr );
	}

	window.sgdDocx = {
		supported: 'function' === typeof window.DecompressionStream && 'function' === typeof window.CompressionStream,
		zip: zip,
		/** @return {Promise<Uint8Array>} nội dung file .docx đã điền. */
		fill: function ( buf, data ) {
			return unzip( buf ).then( function ( files ) {
				files.forEach( function ( f ) {
					if ( ! /^word\/(document|header\d*|footer\d*)\.xml$/.test( f.name ) ) {
						return;
					}
					var doc = new DOMParser().parseFromString( new TextDecoder().decode( f.data ), 'application/xml' );
					walk( [ doc.documentElement ], { root: data, item: null } );
					var xml = new XMLSerializer().serializeToString( doc );
					f.data = new TextEncoder().encode( 0 === xml.indexOf( '<?xml' ) ? xml : '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + xml );
				} );
				return zip( files, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' );
			} ).then( function ( blob ) {
				return blob.arrayBuffer();
			} ).then( function ( b ) {
				return new Uint8Array( b );
			} );
		}
	};
} )();
