<?php
/**
 * Trang. Nội dung có [section] → toàn chiều ngang; nội dung thường → dải tiêu đề + khung chữ.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

get_header();
while ( have_posts() ) :
	the_post();
	if ( sgd_has_layout( get_the_content() ) ) :
		?>
		<div id="content"><?php the_content(); ?></div>
	<?php else : ?>
		<div id="content" class="sgd-single">
			<?php echo sgd_pagehead( get_the_title() ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- đã escape trong hàm. ?>
			<div class="row sgd-single__row"><div class="col large-12"><div class="sgd-content entry-content"><?php the_content(); ?></div></div></div>
		</div>
		<?php
	endif;
endwhile;
get_footer();
