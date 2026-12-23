<?php
/**
 * Shortcode bố cục dùng trong nội dung trang và khối nội dung:
 *  [section bg_color="#fff" padding="50px" padding__sm="28px" dark="true" class=""] … [/section]
 *  [row v_align="middle" h_align="center"] [col span="6" span__md="12" span__sm="12"] … [/col] [/row]
 *  [gap height="30px"]   [block id="slug-khoi"]   [sgd_year]
 * Cùng tên với bố cục cũ của site nên trang đã có hiển thị ngay, không phải soạn lại.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

/**
 * Kích thước CSS an toàn: "50px", "2em 0", "30" (= px). Sai → ''.
 *
 * @param string $v Giá trị.
 * @return string
 */
function sgd_css_len( $v ) {
	$out = array();
	foreach ( preg_split( '/\s+/', trim( (string) $v ) ) as $p ) {
		if ( ! preg_match( '/^-?\d*\.?\d+(px|em|rem|%|vh|vw)?$/', $p, $m ) ) {
			return '';
		}
		$out[] = isset( $m[1] ) || 0.0 === (float) $p ? $p : $p . 'px';
	}
	return implode( ' ', array_slice( $out, 0, 4 ) );
}

/**
 * Màu CSS an toàn.
 *
 * @param string $v Giá trị.
 * @return string
 */
function sgd_css_color( $v ) {
	$v = trim( (string) $v );
	return preg_match( '/^(#[0-9a-f]{3,8}|rgba?\([\d\s.,%\/]+\)|[a-z]{3,20})$/i', $v ) ? $v : '';
}

/**
 * Thuộc tính class/style.
 *
 * @param array $classes Class.
 * @param array $style   Thuộc tính CSS => giá trị.
 * @return string
 */
function sgd_attrs( $classes, $style = array() ) {
	$css = '';
	foreach ( array_filter( $style, 'strlen' ) as $k => $v ) {
		$css .= $k . ':' . $v . ';';
	}
	$names = array_filter( array_map( 'sanitize_html_class', preg_split( '/\s+/', implode( ' ', $classes ) ) ) );
	return ' class="' . esc_attr( implode( ' ', $names ) ) . '"' . ( $css ? ' style="' . esc_attr( $css ) . '"' : '' );
}

/**
 * Giá trị thuộc tính.
 *
 * @param array  $a Thuộc tính.
 * @param string $k Tên.
 * @return string
 */
function sgd_a( $a, $k ) {
	return is_array( $a ) && isset( $a[ $k ] ) ? (string) $a[ $k ] : '';
}

/**
 * Class ẩn/hiện theo thiết bị.
 *
 * @param array $a Thuộc tính.
 * @return string
 */
function sgd_vis( $a ) {
	$v = sgd_a( $a, 'visibility' );
	return in_array( $v, array( 'hidden', 'hide-for-small', 'hide-for-medium', 'show-for-small', 'show-for-medium' ), true ) ? $v : '';
}

/**
 * Khối ngang toàn màn hình.
 *
 * @param array  $a Thuộc tính.
 * @param string $c Nội dung.
 * @return string
 */
function sgd_sc_section( $a, $c = '' ) {
	$style = array( 'background-color' => sgd_css_color( sgd_a( $a, 'bg_color' ) ) );
	foreach ( array( 'padding' => '--p', 'padding__md' => '--p-md', 'padding__sm' => '--p-sm' ) as $k => $var ) {
		$len = sgd_css_len( sgd_a( $a, $k ) );
		if ( '' !== $len ) {
			$style[ $var ] = false === strpos( $len, ' ' ) ? $len . ' 0' : $len;
		}
	}
	$bg = sgd_a( $a, 'bg' );
	if ( $bg ) {
		$url                       = is_numeric( $bg ) ? wp_get_attachment_image_url( (int) $bg, 'full' ) : $bg;
		$style['background-image'] = $url ? 'url(' . esc_url( $url ) . ')' : '';
	}
	$id = sgd_a( $a, 'id' );
	return '<section' . ( $id ? ' id="' . esc_attr( $id ) . '"' : '' ) . sgd_attrs( array( 'section', 'true' === sgd_a( $a, 'dark' ) ? 'dark' : '', sgd_a( $a, 'class' ), sgd_vis( $a ) ), $style ) . '><div class="section-content">' . do_shortcode( $c ) . '</div></section>';
}

/**
 * Hàng.
 *
 * @param array  $a Thuộc tính.
 * @param string $c Nội dung.
 * @return string
 */
function sgd_sc_row( $a, $c = '' ) {
	$cls = array( 'row', sgd_a( $a, 'class' ), sgd_vis( $a ) );
	foreach ( array( 'v_align', 'h_align' ) as $k ) {
		if ( sgd_a( $a, $k ) ) {
			$cls[] = 'align-' . sgd_a( $a, $k );
		}
	}
	if ( sgd_a( $a, 'style' ) ) {
		$cls[] = 'row-' . sgd_a( $a, 'style' );
	}
	return '<div' . sgd_attrs( $cls ) . '>' . do_shortcode( $c ) . '</div>';
}

/**
 * Cột (12 phần).
 *
 * @param array  $a Thuộc tính.
 * @param string $c Nội dung.
 * @return string
 */
function sgd_sc_col( $a, $c = '' ) {
	$n = function ( $k, $d ) use ( $a ) {
		$v = (int) sgd_a( $a, $k );
		return $v >= 1 && $v <= 12 ? $v : $d;
	};
	$lg    = $n( 'span', 12 );
	$cls   = array( 'col', 'small-' . $n( 'span__sm', 12 ), 'medium-' . $n( 'span__md', $lg ), 'large-' . $lg, sgd_a( $a, 'class' ), sgd_vis( $a ) );
	$inner = array( 'padding' => sgd_css_len( sgd_a( $a, 'padding' ) ), 'background-color' => sgd_css_color( sgd_a( $a, 'bg_color' ) ) );
	$al    = sgd_a( $a, 'align' );
	if ( in_array( $al, array( 'left', 'center', 'right' ), true ) ) {
		$inner['text-align'] = $al;
	}
	return '<div' . sgd_attrs( $cls ) . '><div' . sgd_attrs( array( 'col-inner' ), $inner ) . '>' . do_shortcode( $c ) . '</div></div>';
}

/**
 * Khoảng trống dọc.
 *
 * @param array $a Thuộc tính.
 * @return string
 */
function sgd_sc_gap( $a ) {
	$h  = sgd_css_len( sgd_a( $a, 'height' ) );
	$sm = sgd_css_len( sgd_a( $a, 'height__sm' ) );
	return '<div' . sgd_attrs( array( 'gap-element' ), array( '--h' => $h ? $h : '30px', '--h-sm' => $sm ) ) . '></div>';
}

/**
 * Chèn khối nội dung.
 *
 * @param array $a Thuộc tính.
 * @return string
 */
function sgd_sc_block( $a ) {
	return sgd_block_html( sgd_a( $a, 'id' ) );
}

/**
 * Văn bản.
 *
 * @param array  $a Thuộc tính.
 * @param string $c Nội dung.
 * @return string
 */
function sgd_sc_text( $a, $c = '' ) {
	$al = sgd_a( $a, 'text_align' );
	return '<div' . sgd_attrs( array( 'text', sgd_a( $a, 'class' ), sgd_vis( $a ) ), array( 'text-align' => in_array( $al, array( 'left', 'center', 'right' ), true ) ? $al : '', 'color' => sgd_css_color( sgd_a( $a, 'text_color' ) ) ) ) . '>' . do_shortcode( shortcode_unautop( wpautop( trim( $c ) ) ) ) . '</div>';
}

/**
 * HTML tự nhập.
 *
 * @param array  $a Thuộc tính.
 * @param string $c Nội dung.
 * @return string
 */
function sgd_sc_html( $a, $c = '' ) {
	return do_shortcode( $c );
}

/**
 * Ảnh.
 *
 * @param array $a Thuộc tính.
 * @return string
 */
function sgd_sc_image( $a ) {
	$id  = sgd_a( $a, 'id' );
	$img = is_numeric( $id ) ? wp_get_attachment_image( (int) $id, sgd_a( $a, 'image_size' ) ? sgd_a( $a, 'image_size' ) : 'large' ) : ( $id ? '<img src="' . esc_url( $id ) . '" alt="" loading="lazy">' : '' );
	if ( $img && sgd_a( $a, 'link' ) ) {
		$img = '<a href="' . esc_url( sgd_a( $a, 'link' ) ) . '">' . $img . '</a>';
	}
	return $img ? '<div' . sgd_attrs( array( 'img', sgd_a( $a, 'class' ), sgd_vis( $a ) ), array( 'width' => sgd_a( $a, 'width' ) ? min( 100, (int) sgd_a( $a, 'width' ) ) . '%' : '' ) ) . '>' . $img . '</div>' : '';
}

/**
 * Tiêu đề.
 *
 * @param array $a Thuộc tính.
 * @return string
 */
function sgd_sc_heading( $a ) {
	$tag = in_array( sgd_a( $a, 'tag_name' ), array( 'h1', 'h2', 'h3', 'h4' ), true ) ? sgd_a( $a, 'tag_name' ) : 'h3';
	return '<' . $tag . sgd_attrs( array( 'section-title', sgd_a( $a, 'class' ) ) ) . '>' . esc_html( sgd_a( $a, 'text' ) ) . '</' . $tag . '>';
}

/**
 * Nút.
 *
 * @param array $a Thuộc tính.
 * @return string
 */
function sgd_sc_button( $a ) {
	$blank = '_blank' === sgd_a( $a, 'target' );
	return '<a' . sgd_attrs( array( 'button', 'sgd-btn', 'outline' === sgd_a( $a, 'style' ) ? 'is-outline' : '', sgd_a( $a, 'class' ), sgd_vis( $a ) ) ) . ' href="' . esc_url( sgd_a( $a, 'link' ) ) . '"' . ( $blank ? ' target="_blank" rel="noopener"' : '' ) . '>' . esc_html( sgd_a( $a, 'text' ) ) . '</a>';
}

/**
 * Đường kẻ.
 *
 * @return string
 */
function sgd_sc_divider() {
	return '<hr class="divider">';
}

/**
 * Nhóm mục đóng mở.
 *
 * @param array  $a Thuộc tính.
 * @param string $c Nội dung.
 * @return string
 */
function sgd_sc_accordion( $a, $c = '' ) {
	return '<div class="sgd-faq">' . do_shortcode( $c ) . '</div>';
}

/**
 * Một mục đóng mở (cũng dùng cho [tab]).
 *
 * @param array  $a Thuộc tính.
 * @param string $c Nội dung.
 * @return string
 */
function sgd_sc_accordion_item( $a, $c = '' ) {
	return '<details><summary>' . esc_html( sgd_a( $a, 'title' ) ) . '</summary>' . do_shortcode( shortcode_unautop( wpautop( trim( $c ) ) ) ) . '</details>';
}

/**
 * Năm hiện tại.
 *
 * @return string
 */
function sgd_sc_year() {
	return esc_html( wp_date( 'Y' ) );
}

/**
 * Khai báo shortcode (plugin khác đã dùng tên đó thì nhường).
 */
function sgd_layout_shortcodes() {
	$map = array(
		'section'         => 'sgd_sc_section',
		'row'             => 'sgd_sc_row',
		'row_inner'       => 'sgd_sc_row',
		'col'             => 'sgd_sc_col',
		'col_inner'       => 'sgd_sc_col',
		'gap'             => 'sgd_sc_gap',
		'block'           => 'sgd_sc_block',
		'text'            => 'sgd_sc_text',
		'ux_text'         => 'sgd_sc_text',
		'ux_html'         => 'sgd_sc_html',
		'ux_image'        => 'sgd_sc_image',
		'title'           => 'sgd_sc_heading',
		'button'          => 'sgd_sc_button',
		'divider'         => 'sgd_sc_divider',
		'accordion'       => 'sgd_sc_accordion',
		'accordion-item'  => 'sgd_sc_accordion_item',
		'tabgroup'        => 'sgd_sc_accordion',
		'tab'             => 'sgd_sc_accordion_item',
		'sgd_year'        => 'sgd_sc_year',
		'ux_current_year' => 'sgd_sc_year',
	);
	foreach ( $map as $tag => $fn ) {
		if ( ! shortcode_exists( $tag ) ) {
			add_shortcode( $tag, $fn );
		}
	}
}
add_action( 'init', 'sgd_layout_shortcodes', 20 );

/**
 * Nội dung có dùng bố cục [section] / [row] không.
 *
 * @param string $c Nội dung.
 * @return bool
 */
function sgd_has_layout( $c ) {
	return (bool) preg_match( '/\[(section|row)\b/', (string) $c );
}

/**
 * Nội dung bố cục → HTML (không qua the_content).
 *
 * @param string $c Nội dung.
 * @return string
 */
function sgd_layout_html( $c ) {
	return do_shortcode( sgd_has_layout( $c ) ? $c : shortcode_unautop( wpautop( $c ) ) );
}

/**
 * Trang dùng bố cục: không tự chèn <p>/<br> quanh shortcode (các trang, bài khác vẫn chèn như thường).
 *
 * @param string $c Nội dung.
 * @return string
 */
function sgd_autop_guard( $c ) {
	$has = has_filter( 'the_content', 'wpautop' );
	if ( sgd_has_layout( $c ) ) {
		if ( false !== $has ) {
			remove_filter( 'the_content', 'wpautop', $has );
			$GLOBALS['sgd_autop'] = $has;
		}
	} elseif ( false === $has && isset( $GLOBALS['sgd_autop'] ) ) {
		add_filter( 'the_content', 'wpautop', $GLOBALS['sgd_autop'] );
	}
	return $c;
}
add_filter( 'the_content', 'sgd_autop_guard', 1 );
