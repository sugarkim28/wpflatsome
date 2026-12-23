<?php
/**
 * Template Name: Toàn chiều ngang (không tiêu đề)
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;

get_header();
while ( have_posts() ) :
	the_post();
	?>
	<div id="content"><?php the_content(); ?></div>
	<?php
endwhile;
get_footer();
