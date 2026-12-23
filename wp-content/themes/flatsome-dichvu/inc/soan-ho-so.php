<?php
/**
 * Soạn hồ sơ đăng ký kinh doanh – công cụ NỘI BỘ cho nhân viên, nằm trong trang quản trị (menu "Soạn hồ sơ").
 * Không có trang công khai. Trình duyệt tự điền vào mẫu Word trong assets/ho-so rồi tải về, không gửi dữ liệu lên máy chủ.
 * Cập nhật mẫu Word: xem tools/soan-ho-so/README.md trong kho mã nguồn.
 *
 * @package Flatsome_Dichvu
 */

defined( 'ABSPATH' ) || exit;

/**
 * Vai trò "Nhân viên hồ sơ": đăng nhập chỉ thấy công cụ soạn hồ sơ và hồ sơ cá nhân.
 */
function sgd_shs_role() {
	if ( ! get_role( 'sgd_nhan_vien' ) ) {
		add_role( 'sgd_nhan_vien', 'Nhân viên hồ sơ', array( 'read' => true, 'sgd_soan_ho_so' => true ) );
	}
}
add_action( 'admin_init', 'sgd_shs_role' );

/**
 * Quản trị viên, Biên tập viên, Tác giả… (người đăng được bài) cũng dùng được công cụ.
 *
 * @param array $caps Quyền của người dùng.
 * @return array
 */
function sgd_shs_cap( $caps ) {
	if ( ! empty( $caps['publish_posts'] ) ) {
		$caps['sgd_soan_ho_so'] = true;
	}
	return $caps;
}
add_filter( 'user_has_cap', 'sgd_shs_cap' );

/**
 * Mục "Soạn hồ sơ" trên menu quản trị.
 */
function sgd_shs_menu() {
	$hook = add_menu_page( 'Soạn hồ sơ đăng ký kinh doanh', 'Soạn hồ sơ', 'sgd_soan_ho_so', 'sgd-soan-ho-so', 'sgd_shs_page', 'dashicons-media-document', 7 );
	add_action( 'load-' . $hook, 'sgd_shs_load' );
}
add_action( 'admin_menu', 'sgd_shs_menu' );

/**
 * CSS/JS chỉ nạp ở trang công cụ.
 */
function sgd_shs_load() {
	add_action(
		'admin_enqueue_scripts',
		function () {
			$ver = function ( $file ) {
				return SGD_VERSION . '.' . filemtime( SGD_DIR . '/assets/' . $file );
			};
			wp_enqueue_style( 'sgd-soan-ho-so', SGD_URI . '/assets/css/soan-ho-so.css', array(), $ver( 'css/soan-ho-so.css' ) );
			wp_enqueue_script( 'sgd-docx-fill', SGD_URI . '/assets/js/docx-fill.js', array(), $ver( 'js/docx-fill.js' ), true );
			wp_enqueue_script( 'sgd-soan-ho-so', SGD_URI . '/assets/js/soan-ho-so.js', array( 'sgd-docx-fill' ), $ver( 'js/soan-ho-so.js' ), true );
		}
	);
}

/**
 * Trang công cụ. data-user: mỗi tài khoản có bản nháp riêng trên cùng một máy.
 */
function sgd_shs_page() {
	printf(
		'<div class="wrap"><h1>Soạn hồ sơ đăng ký kinh doanh</h1><div class="sgd-shs" id="sgd-shs" data-base="%s" data-ver="%s" data-user="%d"><noscript>Vui lòng bật JavaScript để dùng công cụ soạn hồ sơ.</noscript></div></div>',
		esc_url( SGD_URI . '/assets/ho-so/' ),
		esc_attr( SGD_VERSION ),
		(int) get_current_user_id()
	);
}

/**
 * Nhân viên hồ sơ đăng nhập xong vào thẳng công cụ.
 *
 * @param string           $to      Trang chuyển tới.
 * @param string           $request Trang người dùng yêu cầu.
 * @param WP_User|WP_Error $user    Người dùng.
 * @return string
 */
function sgd_shs_login( $to, $request, $user ) {
	if ( $user instanceof WP_User && in_array( 'sgd_nhan_vien', (array) $user->roles, true ) && ( ! $request || untrailingslashit( admin_url() ) === untrailingslashit( $request ) ) ) {
		return admin_url( 'admin.php?page=sgd-soan-ho-so' );
	}
	return $to;
}
add_filter( 'login_redirect', 'sgd_shs_login', 10, 3 );
