<?php
/**
 * Ô tìm kiếm.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

$sgd_sid = wp_unique_id( 'sgd-s-' );
?>
<form role="search" method="get" class="sgd-sform" action="<?php echo esc_url( home_url( '/' ) ); ?>">
	<label class="screen-reader-text" for="<?php echo esc_attr( $sgd_sid ); ?>"><?php echo esc_html( sgd_t( 'Tìm kiếm', 'Search' ) ); ?></label>
	<input type="search" id="<?php echo esc_attr( $sgd_sid ); ?>" name="s" value="<?php echo esc_attr( get_search_query( false ) ); ?>" placeholder="<?php echo esc_attr( sgd_t( 'Tìm dịch vụ, bài viết…', 'Search…' ) ); ?>">
	<button type="submit" class="button"><?php echo esc_html( sgd_t( 'Tìm', 'Search' ) ); ?></button>
</form>
