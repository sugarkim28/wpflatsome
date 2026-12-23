<?php
/**
 * Đầu trang: thanh trên cùng → logo + hotline → thanh menu; menu điện thoại dạng ngăn kéo.
 *
 * @package TinHoc119
 */

defined( 'ABSPATH' ) || exit;
?>
<!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo( 'charset' ); ?>">
<meta name="viewport" content="width=device-width, initial-scale=1">
<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<a class="skip-link screen-reader-text" href="#main"><?php echo esc_html( sgd_t( 'Bỏ qua nội dung', 'Skip to content' ) ); ?></a>
<div id="wrapper">
	<header id="header" class="header">
		<div id="top-bar" class="header-top">
			<div class="container header-row">
				<?php echo do_shortcode( '[sgd_topbar side="left"]' ); ?>
				<?php echo do_shortcode( '[sgd_topbar side="right"]' ); ?>
			</div>
		</div>
		<div id="masthead" class="header-main">
			<div class="container header-row">
				<div id="logo" class="logo">
					<a href="<?php echo esc_url( function_exists( 'pll_home_url' ) ? pll_home_url() : home_url( '/' ) ); ?>" rel="home"><img src="<?php echo esc_url( sgd_logo_url() ); ?>" alt="<?php echo esc_attr( sgd_opt( 'company' ) ); ?>" width="240" height="48"></a>
				</div>
				<div class="header-info">
					<?php echo do_shortcode( '[sgd_header_info]' ); ?>
					<button type="button" class="header-menu-btn" aria-controls="main-menu" aria-expanded="false" aria-label="<?php echo esc_attr( sgd_t( 'Mở menu', 'Open menu' ) ); ?>"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg></button>
				</div>
			</div>
		</div>
		<nav id="wide-nav" class="header-bottom" aria-label="<?php echo esc_attr( sgd_t( 'Menu chính', 'Main menu' ) ); ?>">
			<div class="container"><?php sgd_nav( 'desktop' ); ?></div>
		</nav>
	</header>
	<?php do_action( 'sgd_after_header' ); ?>
	<main id="main">
