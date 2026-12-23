<?php
/**
 * Cuối trang: khối nội dung "footer-website" (hoặc bản tiếng Anh) + dòng bản quyền + menu điện thoại.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

$sgd_copy = trim( (string) get_theme_mod( 'footer_left_text', '' ) );
if ( '' === $sgd_copy ) {
	$sgd_copy = 'Copyright [sgd_year] © <strong>' . esc_html( sgd_opt( 'company_full' ) ) . '</strong>. All rights reserved.';
}
?>
	</main>
	<footer id="footer" class="footer-wrapper">
		<?php echo sgd_block_html( get_theme_mod( 'footer_block', 'footer-website' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- nội dung do quản trị viên soạn. ?>
		<div class="absolute-footer dark"><div class="container"><?php echo do_shortcode( wp_kses_post( $sgd_copy ) ); ?></div></div>
	</footer>
</div>
<button type="button" id="top-link" class="back-to-top" hidden aria-label="<?php echo esc_attr( sgd_t( 'Lên đầu trang', 'Back to top' ) ); ?>"><i class="icon-angle-down" aria-hidden="true"></i></button>
<div class="off-canvas" id="main-menu" role="dialog" aria-modal="true" aria-label="Menu" hidden>
	<div class="mobile-sidebar"><?php sgd_nav( 'mobile' ); ?></div>
	<button type="button" class="off-canvas-close" aria-label="<?php echo esc_attr( sgd_t( 'Đóng menu', 'Close menu' ) ); ?>"><svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button>
</div>
<?php wp_footer(); ?>
</body>
</html>
