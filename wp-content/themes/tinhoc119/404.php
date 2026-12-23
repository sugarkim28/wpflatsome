<?php
/**
 * Không tìm thấy trang.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

get_header();
?>
<div id="content" class="sgd-404">
	<p class="sgd-404__num" aria-hidden="true">404</p>
	<div>
		<h1><?php echo esc_html( sgd_t( 'Rất tiếc! Không tìm thấy trang.', 'Sorry! Page not found.' ) ); ?></h1>
		<p><?php echo esc_html( sgd_t( 'Trang có thể đã đổi địa chỉ hoặc không còn. Bạn thử tìm kiếm hoặc xem danh sách dịch vụ.', 'The page may have moved or no longer exists. Try searching or browse our services.' ) ); ?></p>
		<?php get_search_form(); ?>
		<p><a href="<?php echo esc_url( get_post_type_archive_link( 'dich_vu' ) ); ?>"><?php echo esc_html( sgd_t( 'Xem tất cả dịch vụ →', 'View all services →' ) ); ?></a></p>
	</div>
</div>
<?php
get_footer();
