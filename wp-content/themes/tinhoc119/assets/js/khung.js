/**
 * Khung theme: menu điện thoại, menu con, header thu gọn khi cuộn, nút lên đầu trang. Không dùng thư viện.
 */
( function () {
	'use strict';
	var root = document.documentElement, header = document.getElementById( 'header' ),
		menu = document.getElementById( 'main-menu' ), btn = document.querySelector( '.header-menu-btn' ), topBtn = document.getElementById( 'top-link' );

	// Menu điện thoại.
	function toggle( on ) {
		menu.hidden = ! on;
		btn.setAttribute( 'aria-expanded', on ? 'true' : 'false' );
		root.classList.toggle( 'has-off-canvas', on );
		( on ? menu.querySelector( '.off-canvas-close' ) : btn ).focus( { preventScroll: true } );
	}
	if ( menu && btn ) {
		btn.addEventListener( 'click', function () {
			toggle( true );
		} );
		menu.addEventListener( 'click', function ( e ) {
			var t = e.target.closest( '.toggle' ), a = e.target.closest( 'a' );
			if ( t ) {
				var on = 'true' !== t.getAttribute( 'aria-expanded' );
				t.setAttribute( 'aria-expanded', on ? 'true' : 'false' );
				t.parentNode.classList.toggle( 'is-open', on );
			} else if ( e.target === menu || e.target.closest( '.off-canvas-close' ) || ( a && '#' === ( a.getAttribute( 'href' ) || '' ).charAt( 0 ) ) ) {
				toggle( false );
			}
		} );
		menu.addEventListener( 'keydown', function ( e ) {
			if ( 'Escape' === e.key ) {
				toggle( false );
			} else if ( 'Tab' === e.key ) { // giữ con trỏ trong menu đang mở
				var f = Array.prototype.filter.call( menu.querySelectorAll( 'a[href],button' ), function ( x ) {
					return x.offsetParent;
				} ), first = f[ 0 ], last = f[ f.length - 1 ];
				if ( e.shiftKey && document.activeElement === first ) {
					e.preventDefault();
					last.focus();
				} else if ( ! e.shiftKey && document.activeElement === last ) {
					e.preventDefault();
					first.focus();
				}
			}
		} );
		// Xoay ngang / phóng to cửa sổ sang giao diện máy tính thì đóng ngăn kéo.
		window.matchMedia( '(min-width: 1000px)' ).addEventListener( 'change', function ( m ) {
			if ( m.matches && ! menu.hidden ) {
				toggle( false );
			}
		} );
	}

	// Menu con trên máy tính: rê chuột / phím Tab do CSS lo; màn hình cảm ứng: chạm lần 1 mở, lần 2 vào trang. Esc để đóng.
	document.querySelectorAll( '#wide-nav .nav > .has-dropdown' ).forEach( function ( li ) {
		var a = li.querySelector( 'a' ), touch = false;
		a.setAttribute( 'aria-haspopup', 'true' );
		a.addEventListener( 'pointerdown', function ( e ) {
			touch = 'touch' === e.pointerType;
		} );
		a.addEventListener( 'click', function ( e ) {
			if ( touch && ! li.classList.contains( 'is-open' ) ) {
				e.preventDefault();
				document.querySelectorAll( '#wide-nav .is-open' ).forEach( function ( x ) {
					x.classList.remove( 'is-open' );
				} );
				li.classList.add( 'is-open' );
			}
		} );
		li.addEventListener( 'keydown', function ( e ) {
			if ( 'Escape' === e.key ) {
				li.classList.add( 'is-closed' );
				a.focus();
			}
		} );
		[ 'mouseleave', 'focusout' ].forEach( function ( ev ) {
			li.addEventListener( ev, function ( e ) {
				if ( ! li.contains( e.relatedTarget ) ) {
					li.classList.remove( 'is-closed', 'is-open' );
				}
			} );
		} );
	} );
	document.addEventListener( 'pointerdown', function ( e ) {
		if ( ! e.target.closest( '#wide-nav .is-open' ) ) {
			document.querySelectorAll( '#wide-nav .is-open' ).forEach( function ( x ) {
				x.classList.remove( 'is-open' );
			} );
		}
	} );

	// Cuộn trang.
	var wait = false;
	function onScroll() {
		wait = false;
		var y = window.pageYOffset;
		if ( header ) {
			// Hai ngưỡng khác nhau để header không nhấp nháy ở ranh giới.
			header.classList.toggle( 'stuck', header.classList.contains( 'stuck' ) ? y > 40 : y > 120 );
		}
		if ( topBtn ) {
			topBtn.hidden = y < 600;
		}
	}
	window.addEventListener( 'scroll', function () {
		if ( ! wait ) {
			wait = true;
			requestAnimationFrame( onScroll );
		}
	}, { passive: true } );
	onScroll();
	if ( topBtn ) {
		topBtn.addEventListener( 'click', function () {
			window.scrollTo( { top: 0, behavior: window.matchMedia( '(prefers-reduced-motion: reduce)' ).matches ? 'auto' : 'smooth' } );
		} );
	}
} )();
