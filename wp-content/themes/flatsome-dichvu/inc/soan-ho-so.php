<?php
/**
 * Soạn hồ sơ đăng ký kinh doanh nhanh: shortcode [sgd_soan_ho_so].
 * Khách điền từng bước, trình duyệt tự điền vào mẫu Word trong assets/ho-so rồi tải về (không gửi dữ liệu lên máy chủ).
 * Cập nhật mẫu Word: xem tools/soan-ho-so/README.md trong kho mã nguồn.
 *
 * @package Flatsome_Dichvu
 */

defined( 'ABSPATH' ) || exit;

/**
 * Shortcode công cụ soạn hồ sơ.
 *
 * @return string
 */
function sgd_sc_soan_ho_so() {
	$ver = function ( $file ) {
		return SGD_VERSION . '.' . filemtime( SGD_DIR . '/assets/' . $file );
	};
	wp_enqueue_script( 'sgd-docx-fill', SGD_URI . '/assets/js/docx-fill.js', array(), $ver( 'js/docx-fill.js' ), array( 'in_footer' => true, 'strategy' => 'defer' ) );
	wp_enqueue_script( 'sgd-soan-ho-so', SGD_URI . '/assets/js/soan-ho-so.js', array( 'sgd-docx-fill' ), $ver( 'js/soan-ho-so.js' ), array( 'in_footer' => true, 'strategy' => 'defer' ) );
	return sprintf(
		'<div class="sgd-shs" id="sgd-shs" data-base="%s" data-ver="%s"><noscript>Vui lòng bật JavaScript để dùng công cụ soạn hồ sơ.</noscript></div>',
		esc_url( SGD_URI . '/assets/ho-so/' ),
		esc_attr( SGD_VERSION )
	);
}
add_shortcode( 'sgd_soan_ho_so', 'sgd_sc_soan_ho_so' );

/**
 * Trang hiện tại có công cụ soạn hồ sơ không (để không tự bật popup khi khách đang điền).
 *
 * @return bool
 */
function sgd_is_soan_ho_so() {
	$p = is_singular() ? get_post() : null;
	return $p && has_shortcode( $p->post_content, 'sgd_soan_ho_so' );
}

/**
 * Nội dung trang Soạn hồ sơ.
 *
 * @return string
 */
function sgd_soan_ho_so_content() {
	return '[sgd_pagehead title="Soạn hồ sơ đăng ký kinh doanh online" sub="Điền thông tin một lần, tải trọn bộ hồ sơ Word theo mẫu của Bộ Tài chính. Miễn phí, không cần đăng ký tài khoản."]
[section bg_color="#ffffff" padding="50px"]
[row]
[col span="12"]
[sgd_soan_ho_so]
[/col]
[/row]
[/section]';
}

/**
 * Tạo trang /soan-ho-so/ nếu chưa có.
 */
function sgd_soan_ho_so_page() {
	if ( ! get_page_by_path( 'soan-ho-so', OBJECT, 'page' ) ) {
		sgd_demo_post( array( 'post_type' => 'page', 'post_name' => 'soan-ho-so', 'post_title' => 'Soạn hồ sơ online', 'post_content' => sgd_soan_ho_so_content() ), array( '_wp_page_template' => 'page-blank.php' ) );
	}
}
