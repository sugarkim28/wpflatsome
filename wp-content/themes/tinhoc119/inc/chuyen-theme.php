<?php
/**
 * Chuyển từ theme cũ (Flatsome Dịch vụ): WordPress lưu tuỳ biến riêng cho từng theme, nên khi đổi theme phải
 * mang theo hotline, email, màu, logo, menu, footer, CSS thêm và mã nhúng. Chỉ đọc dữ liệu cũ, không sửa, không xoá –
 * kích hoạt lại theme cũ là mọi thứ như trước.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

const SGD_OLD_THEME = 'flatsome-dichvu';

/**
 * Tuỳ biến lấy từ theme cũ.
 *
 * @return array
 */
function sgd_old_mods() {
	$old = get_option( 'theme_mods_' . SGD_OLD_THEME );
	if ( ! is_array( $old ) ) {
		return array();
	}
	$new = array();
	foreach ( $old as $k => $v ) {
		if ( 0 === strpos( $k, 'sgd_' ) || in_array( $k, array( 'site_logo', 'nav_menu_locations', 'footer_block', 'footer_left_text' ), true ) ) {
			$new[ $k ] = $v;
		}
	}
	// Logo mặc định của Flatsome thì bỏ, dùng logo có sẵn trong theme.
	if ( isset( $new['site_logo'] ) && is_string( $new['site_logo'] ) && false !== strpos( $new['site_logo'], '/themes/flatsome' ) ) {
		unset( $new['site_logo'] );
	}
	$join = function ( $keys ) use ( $old ) {
		$out = array();
		foreach ( $keys as $k ) {
			if ( ! empty( $old[ $k ] ) && is_string( $old[ $k ] ) ) {
				$out[] = $old[ $k ];
			}
		}
		return implode( "\n", $out );
	};
	$new['sgd_code_head'] = $join( array( 'html_scripts_header' ) );
	$new['sgd_code_body'] = $join( array( 'html_scripts_after_body', 'html_scripts_before_body', 'html_scripts_footer' ) );
	return array_filter(
		$new,
		function ( $v ) {
			return '' !== $v;
		}
	);
}

/**
 * Xem trước (Tuỳ biến trực tiếp) khi chưa kích hoạt: đã thấy đúng thông tin của site.
 *
 * @param mixed $val Giá trị mặc định.
 * @return mixed
 */
function sgd_preview_mods( $val ) {
	$old = sgd_old_mods();
	return $old ? $old : $val;
}
add_filter( 'default_option_theme_mods_' . get_option( 'template' ), 'sgd_preview_mods' );

/**
 * Lúc kích hoạt: chép tuỳ biến, menu theo ngôn ngữ (Polylang), CSS thêm. Chạy 1 lần.
 */
function sgd_migrate() {
	$slug = get_option( 'stylesheet' );
	if ( get_theme_mod( 'sgd_migrated' ) || SGD_OLD_THEME === $slug ) {
		return;
	}
	foreach ( sgd_old_mods() as $k => $v ) {
		set_theme_mod( $k, $v );
	}

	// Polylang lưu menu theo theme + ngôn ngữ.
	if ( function_exists( 'PLL' ) && isset( PLL()->options ) ) {
		$opt = PLL()->options;
		$obj = is_object( $opt ) && method_exists( $opt, 'get' ) && method_exists( $opt, 'set' );
		$nav = $obj ? (array) $opt->get( 'nav_menus' ) : (array) ( $opt['nav_menus'] ?? array() );
		if ( ! empty( $nav[ SGD_OLD_THEME ] ) ) {
			$nav[ $slug ] = array_intersect_key( $nav[ SGD_OLD_THEME ], array( 'primary' => 1, 'primary_mobile' => 1 ) );
			if ( $obj ) {
				$opt->set( 'nav_menus', $nav );
				if ( method_exists( $opt, 'save' ) ) {
					$opt->save();
				}
			} else {
				$all              = (array) get_option( 'polylang', array() );
				$all['nav_menus'] = $nav;
				update_option( 'polylang', $all );
			}
		}
	}

	// CSS bổ sung.
	$old = (array) get_option( 'theme_mods_' . SGD_OLD_THEME );
	$css = trim( wp_get_custom_css( SGD_OLD_THEME ) . "\n" . ( isset( $old['html_custom_css'] ) && is_string( $old['html_custom_css'] ) ? $old['html_custom_css'] : '' ) );
	if ( '' !== $css && '' === trim( wp_get_custom_css( $slug ) ) ) {
		wp_update_custom_css_post( $css, array( 'stylesheet' => $slug ) );
	}

	set_theme_mod( 'sgd_migrated', SGD_VERSION );
	update_option( 'sgd_flush_rules', 1, false );
}
add_action( 'after_switch_theme', 'sgd_migrate', 5 );

/**
 * Ảnh trong nội dung cũ trỏ vào thư mục theme cũ → thư mục theme này (xoá theme cũ không bị mất ảnh).
 *
 * @param string $html HTML.
 * @return string
 */
function sgd_old_asset_urls( $html ) {
	return str_replace( '/themes/' . SGD_OLD_THEME . '/assets/', '/themes/' . get_template() . '/assets/', (string) $html );
}
add_filter( 'the_content', 'sgd_old_asset_urls', 99 );
add_filter( 'sgd_block_output', 'sgd_old_asset_urls' );
