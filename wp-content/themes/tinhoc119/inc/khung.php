<?php
/**
 * Khung theme: khai báo tính năng, vị trí menu, "Khối nội dung" (footer…), HTML của menu, tuỳ biến logo và mã nhúng.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

/**
 * Tính năng theme.
 */
function sgd_setup() {
	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'automatic-feed-links' );
	add_theme_support( 'responsive-embeds' );
	add_theme_support( 'align-wide' );
	add_theme_support( 'html5', array( 'search-form', 'gallery', 'caption', 'style', 'script', 'navigation-widgets' ) );
	register_nav_menus(
		array(
			'primary'        => 'Menu chính (máy tính)',
			'primary_mobile' => 'Menu điện thoại',
		)
	);
	$GLOBALS['content_width'] = 750;
}
add_action( 'after_setup_theme', 'sgd_setup' );

/**
 * "Khối nội dung": đoạn dùng chung như footer. Giữ tên loại nội dung "blocks" để dùng tiếp khối đã có trên site.
 */
function sgd_register_blocks_type() {
	register_post_type(
		'blocks',
		array(
			'labels'       => array(
				'name'          => 'Khối nội dung',
				'singular_name' => 'Khối nội dung',
				'add_new_item'  => 'Thêm khối nội dung',
				'edit_item'     => 'Sửa khối nội dung',
			),
			'public'       => false,
			'show_ui'      => true,
			'show_in_rest' => false,
			'menu_icon'    => 'dashicons-screenoptions',
			'supports'     => array( 'title', 'editor', 'revisions' ),
			'map_meta_cap' => true,
		)
	);
}
add_action( 'init', 'sgd_register_blocks_type' );

/**
 * HTML của một khối nội dung.
 *
 * @param string|int $id Slug hoặc ID.
 * @return string
 */
function sgd_block_html( $id ) {
	static $open = array();
	$p = is_numeric( $id ) ? get_post( (int) $id ) : get_page_by_path( sanitize_title( $id ), OBJECT, 'blocks' );
	if ( ! $p || 'blocks' !== $p->post_type || 'publish' !== $p->post_status || isset( $open[ $p->ID ] ) ) {
		return '';
	}
	$open[ $p->ID ] = 1; // Khối tự gọi lại chính nó thì dừng.
	$html           = apply_filters( 'sgd_block_output', sgd_layout_html( $p->post_content ) );
	unset( $open[ $p->ID ] );
	return $html;
}

/**
 * Class cho mục menu: mục đang xem = active.
 *
 * @param array    $classes Class.
 * @param WP_Post  $item    Mục.
 * @param stdClass $args    Tham số.
 * @return array
 */
function sgd_nav_item_class( $classes, $item, $args ) {
	if ( empty( $args->sgd_nav ) ) {
		return $classes;
	}
	if ( array_intersect( array( 'current-menu-item', 'current-menu-parent', 'current-menu-ancestor' ), (array) $classes ) ) {
		$classes[] = 'active';
	}
	if ( in_array( 'menu-item-has-children', (array) $classes, true ) ) {
		$classes[] = 'has-dropdown';
	}
	return $classes;
}
add_filter( 'nav_menu_css_class', 'sgd_nav_item_class', 10, 3 );

/**
 * Class cho menu con.
 *
 * @param array    $classes Class.
 * @param stdClass $args    Tham số.
 * @return array
 */
function sgd_nav_sub_class( $classes, $args ) {
	if ( ! empty( $args->sgd_nav ) ) {
		$classes[] = 'mobile' === $args->sgd_nav ? 'children' : 'nav-dropdown';
	}
	return $classes;
}
add_filter( 'nav_menu_submenu_css_class', 'sgd_nav_sub_class', 10, 2 );

/**
 * Mũi tên (máy tính) / nút mở menu con (điện thoại).
 *
 * @param string   $html  HTML liên kết.
 * @param WP_Post  $item  Mục.
 * @param int      $depth Cấp.
 * @param stdClass $args  Tham số.
 * @return string
 */
function sgd_nav_item_html( $html, $item, $depth, $args ) {
	if ( empty( $args->sgd_nav ) || ! in_array( 'menu-item-has-children', (array) $item->classes, true ) ) {
		return $html;
	}
	if ( 'mobile' === $args->sgd_nav ) {
		/* translators: tên mục menu. */
		return $html . '<button type="button" class="toggle" aria-expanded="false" aria-label="' . esc_attr( sgd_t( 'Mở mục con: ', 'Expand: ' ) . wp_strip_all_tags( $item->title ) ) . '"><i class="icon-angle-down" aria-hidden="true"></i></button>';
	}
	return 0 === $depth ? str_replace( '</a>', '<i class="icon-angle-down" aria-hidden="true"></i></a>', $html ) : $html;
}
add_filter( 'walker_nav_menu_start_el', 'sgd_nav_item_html', 10, 4 );

/**
 * In menu.
 *
 * @param string $type desktop | mobile.
 */
function sgd_nav( $type ) {
	$mobile = 'mobile' === $type;
	$loc    = $mobile && has_nav_menu( 'primary_mobile' ) ? 'primary_mobile' : 'primary';
	if ( ! has_nav_menu( $loc ) ) {
		return;
	}
	wp_nav_menu(
		array(
			// Chưa gán "Menu điện thoại" thì dùng Menu chính.
			'theme_location' => $loc,
			'container'      => false,
			'menu_id'        => $mobile ? 'sgd-mnav' : 'sgd-nav',
			'menu_class'     => $mobile ? 'nav nav-sidebar nav-vertical' : 'nav header-nav header-bottom-nav',
			'depth'          => 3,
			'sgd_nav'        => $type,
			'fallback_cb'    => false,
		)
	);
}

/**
 * URL logo (Tuỳ biến → Logo; chưa có thì logo SVG trong theme).
 *
 * @return string
 */
function sgd_logo_url() {
	$logo = get_theme_mod( 'site_logo' );
	$url  = is_numeric( $logo ) ? wp_get_attachment_image_url( (int) $logo, 'full' ) : $logo;
	return $url ? $url : SGD_URI . '/assets/img/logo-119.svg';
}

/**
 * Tuỳ biến: logo, dòng bản quyền, mã nhúng (Google Analytics, xác minh…).
 *
 * @param WP_Customize_Manager $c Manager.
 */
function sgd_khung_customize( $c ) {
	$raw = function ( $v ) {
		return current_user_can( 'unfiltered_html' ) ? $v : wp_kses_post( $v );
	};
	$c->add_section( 'sgd_khung', array( 'title' => 'Logo & mã nhúng', 'panel' => 'sgd_panel', 'priority' => 5 ) );
	$c->add_setting( 'site_logo', array( 'default' => '', 'sanitize_callback' => 'esc_url_raw' ) );
	$c->add_control( new WP_Customize_Image_Control( $c, 'site_logo', array( 'label' => 'Logo (trống = logo Tin Học 119 có sẵn)', 'section' => 'sgd_khung' ) ) );
	$c->add_setting( 'footer_left_text', array( 'default' => '', 'sanitize_callback' => 'wp_kses_post' ) );
	$c->add_control( 'footer_left_text', array( 'label' => 'Dòng bản quyền cuối trang (trống = tự tạo)', 'section' => 'sgd_khung', 'type' => 'textarea' ) );
	$c->add_setting( 'sgd_code_head', array( 'default' => '', 'sanitize_callback' => $raw ) );
	$c->add_control( 'sgd_code_head', array( 'label' => 'Mã chèn vào <head> (Google Analytics, thẻ xác minh…)', 'section' => 'sgd_khung', 'type' => 'textarea' ) );
	$c->add_setting( 'sgd_code_body', array( 'default' => '', 'sanitize_callback' => $raw ) );
	$c->add_control( 'sgd_code_body', array( 'label' => 'Mã chèn cuối trang', 'section' => 'sgd_khung', 'type' => 'textarea' ) );
}
add_action( 'customize_register', 'sgd_khung_customize', 20 );

/**
 * In mã nhúng do quản trị viên nhập.
 */
function sgd_code_head() {
	echo get_theme_mod( 'sgd_code_head', '' ) . "\n"; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- chỉ người có quyền unfiltered_html nhập được.
}
add_action( 'wp_head', 'sgd_code_head', 50 );

/**
 * In mã nhúng cuối trang.
 */
function sgd_code_body() {
	echo get_theme_mod( 'sgd_code_body', '' ) . "\n"; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- như trên.
}
add_action( 'wp_footer', 'sgd_code_body', 50 );
