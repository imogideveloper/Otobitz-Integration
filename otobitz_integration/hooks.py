app_name = "otobitz_integration"
app_title = "OtoBitz Integration"
app_publisher = "Otoexpert"
app_description = "Realtime sync from OtoBitzLite/OtoXpert into ERPNext"
app_email = "imogierpnext@gmail.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["frappe/erpnext"]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "otobitz_integration",
# 		"logo": "/assets/otobitz_integration/logo.png",
# 		"title": "OtoBitz Integration",
# 		"route": "/otobitz_integration",
# 		"has_permission": "otobitz_integration.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = [
	"/assets/otobitz_integration/css/desk.css?v=35",
	"/assets/otobitz_integration/css/otobitz_report_financial.css?v=16",
]
# The query string is a manual cache-buster: app_include_js isn't routed
# through esbuild's content-hashed .bundle.js/assets.json manifest (that only
# applies to paths containing ".bundle."), so without it the browser caches
# this file indefinitely and never re-fetches it after an edit - navigating
# within the SPA doesn't even re-run <script> tags, so only a hard refresh
# would ever show a change, and a plain refresh could still serve the stale
# cached copy. Bump the v=N for a file every time that file changes.
app_include_js = [
	"/assets/otobitz_integration/js/otobitz_navbar.js?v=17",
	"/assets/otobitz_integration/js/otobitz_group_by.js?v=12",
	"/assets/otobitz_integration/js/otobitz_favorites.js?v=2",
	"/assets/otobitz_integration/js/otobitz_list_page_length.js?v=1",
	"/assets/otobitz_integration/js/otobitz_list_pager.js?v=1",
	"/assets/otobitz_integration/js/otobitz_wilayah_id.js?v=1",
	"/assets/otobitz_integration/js/otobitz_address_quick_entry.js?v=1",
	"/assets/otobitz_integration/js/otobitz_list_hscroll.js?v=1",
	"/assets/otobitz_integration/js/otobitz_switch_check.js?v=9",
	"/assets/otobitz_integration/js/otobitz_global_search.js?v=19",
	"/assets/otobitz_integration/js/otobitz_report_financial.js?v=34",
	"/assets/otobitz_integration/js/otobitz_report_links.js?v=1",
	"/assets/otobitz_integration/js/otobitz_grid_fit.js?v=2",
	"/assets/otobitz_integration/js/otobitz_link_all_options.js?v=1",
	"/assets/otobitz_integration/js/vendor/html-to-image.js?v=1",
	"/assets/otobitz_integration/js/otobitz_screenshot.js?v=2",
	"/assets/otobitz_integration/js/otobitz_raw_data_view.js?v=2",
	"/assets/otobitz_integration/js/otobitz_view_raw_json.js?v=3",
	"/assets/otobitz_integration/js/otobitz_branch_switcher.js?v=10",
	"/assets/otobitz_integration/js/otobitz_field_description_icon.js?v=2",
]

# include js, css files in header of web template
# web_include_css = "/assets/otobitz_integration/css/otobitz_integration.css"
# web_include_js = "/assets/otobitz_integration/js/otobitz_integration.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "otobitz_integration/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
	"Payroll Entry": "public/js/payroll_entry_branch_cost_center.js",
	# Sub-Contract (OPL) selalu tampil tapi tidak bisa diklik, seperti Odoo; Technician hanya dari cabang SO
	"Sales Order": ["public/js/sales_order_subcontract.js", "public/js/sales_order_technician.js"],
	# User form: every button in one "Actions" dropdown (as the auto_trust site)
	"User": "public/js/user_form_actions.js",
	# Asset form: its connections in one "Transaksi" menu on the tab bar (as the auto_trust site)
	"Asset": "public/js/asset_form.js",
}
doctype_list_js = {
	"OtoBitz Failed Sync": "public/js/otobitz_failed_sync_list.js",
	"Employee": "public/js/employee_list.js",
}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "otobitz_integration/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "otobitz_integration.utils.jinja_methods",
# 	"filters": "otobitz_integration.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "otobitz_integration.install.before_install"
# after_install = "otobitz_integration.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "otobitz_integration.uninstall.before_uninstall"
# after_uninstall = "otobitz_integration.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

after_app_install = "otobitz_integration.install.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "otobitz_integration.utils.before_app_uninstall"
# after_app_uninstall = "otobitz_integration.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "otobitz_integration.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "otobitz_integration.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["otobitz_integration.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	"OtoBitz SO Detail": "otobitz_integration.otobitz_integration.doctype.otobitz_so_detail.otobitz_so_detail.get_permission_query_conditions",
	# Per-user menu blocks: a blocked DocType lists nothing for that user (menu_block.py)
	"*": "otobitz_integration.menu_block.permission_query_conditions",
}

# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }
# Per-user menu blocks: documents of a blocked DocType can't be opened (menu_block.py)
has_permission = {
	"*": "otobitz_integration.menu_block.has_permission",
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Customer": {
		"before_insert": "otobitz_integration.customer_id.assign_manual_customer_id",
	},
	"Sales Order": {
		"before_insert": "otobitz_integration.sales_order.set_next_service_date",
		"before_validate": "otobitz_integration.sales_order.set_default_payment_terms",
		"validate": ["otobitz_integration.uom_rounding.round_stock_qty", "otobitz_integration.sales_order.set_subcontract_flag"],
	},
	"Sales Invoice": {
		"autoname": "otobitz_integration.sales_invoice.set_branch_naming_series",
		"before_validate": "otobitz_integration.sales_invoice.set_default_payment_terms",
		"on_submit": [
				"otobitz_integration.round_off_cost_center.follow_item_cost_center",
				"otobitz_integration.sales_invoice.create_cogs_entry",
				"otobitz_integration.sales_invoice.populate_journal_items"
			],
			"on_cancel": "otobitz_integration.sales_invoice.cancel_cogs_entry",
		"validate": [
			"otobitz_integration.sales_invoice.set_default_payment_reference",
			"otobitz_integration.sales_invoice.set_default_accounting_date",
			"otobitz_integration.uom_rounding.round_stock_qty"
		]
	},
	"Purchase Order": {
		"autoname": "otobitz_integration.purchase_order.set_branch_naming_series",
		"validate": ["otobitz_integration.purchase_order.track", "otobitz_integration.uom_rounding.round_stock_qty"],
		"before_update_after_submit": "otobitz_integration.purchase_order.track",
		"on_submit": "otobitz_integration.purchase_order.track_on_submit",
		# approved by its Approval Setting approver (imogi_finance approval.approve)
		"on_approved": "otobitz_integration.purchase_order.stamp_confirmation_date"
	},
	"Journal Entry": {
		"autoname": "otobitz_integration.journal_entry.set_branch_naming_series",
		"before_validate": "otobitz_integration.journal_entry.fill_line_branch"
	},
	"Payment Entry": {
		"autoname": "otobitz_integration.payment_entry.set_branch_naming_series",
		"validate": [
			"otobitz_integration.payment_entry.set_branch_cash_account",
			# ID Customer of a payment from a Customer (no fetch_from on party: a Supplier has no such column)
			"otobitz_integration.payment_entry.fill_customer_id",
		],
		"on_submit": "otobitz_integration.purchase_order.on_payment_entry",
		"on_cancel": "otobitz_integration.purchase_order.on_payment_entry"
	},
	"Purchase Invoice": {
		"autoname": "otobitz_integration.purchase_invoice.set_branch_naming_series",
		"validate": ["otobitz_integration.purchase_invoice.track", "otobitz_integration.uom_rounding.round_stock_qty"],
		"before_update_after_submit": "otobitz_integration.purchase_invoice.track",
		"on_submit": [
			"otobitz_integration.round_off_cost_center.follow_item_cost_center",
			"otobitz_integration.purchase_order.on_purchase_invoice",
			"otobitz_integration.purchase_invoice.populate_journal_items"
		],
		"on_cancel": "otobitz_integration.purchase_order.on_purchase_invoice"
	},
	# Per-user menu blocks (menu_block.py)
	"User": {
		"validate": "otobitz_integration.menu_block.validate_user",
		"on_update": [
			"otobitz_integration.menu_block.clear_user_cache",
			"otobitz_integration.menu_block.sync_granted_menus",
		],
	},
}

# Per-user menu blocks: hide blocked DocTypes from the desk (menu_block.py)
extend_bootinfo = "otobitz_integration.menu_block.extend_bootinfo"

# Scheduled Tasks
# ---------------

scheduler_events = {
	"cron": {
		# checks every 15 min, but only actually triggers a sync once per
		# hour listed in OtoBitz Settings' "Jam Sync" - see
		# orchestrator.trigger_scheduled_sync()'s own docstring for why
		"*/15 * * * *": [
			"otobitz_integration.otobitz_integration.sync.orchestrator.trigger_scheduled_sync",
		],
	},
	"daily": [
		"otobitz_integration.otobitz_integration.sync.reconciliation.daily_reconciliation_check",
		"otobitz_integration.otobitz_integration.sync.reconciliation.daily_failed_sync_digest",
	],
}

after_migrate = [
	"otobitz_integration.install.reapply_fixtures",
	"otobitz_integration.install.hide_desktop_icons",
	# P&L per Cost Center di sidebar Financial Reports, di bawah Profit and Loss (seperti situs auto_trust)
	"otobitz_integration.financial_sidebar.ensure_pl_per_cost_center_link",
	# Assets sidebar: Dashboard opens the "Aset Tetap" page (seperti situs auto_trust)
	"otobitz_integration.asset_sidebar.relink_asset_dashboard",
	# PO / PI Approval Workflow: status submitted dihitung ERPNext sendiri, tidak dipaksa workflow (approve PO/PI yang sudah ditagih/dibayar)
	"otobitz_integration.workflow_status_fix.drop_forced_status",
]

# Fixtures
# --------

fixtures = [
	{"dt": "Custom Field", "filters": [["module", "=", "OtoBitz Integration"]]},
	{"dt": "Property Setter", "filters": [["module", "=", "OtoBitz Integration"]]},
	{"dt": "Client Script", "filters": [["module", "=", "OtoBitz Integration"]]},
	{"dt": "List View Settings", "filters": [["name", "in", ["Sales Order", "Sales Invoice", "Payment Entry", "Purchase Invoice", "Purchase Order"]]]},
]

# Testing
# -------

# before_tests = "otobitz_integration.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "otobitz_integration.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "otobitz_integration.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "otobitz_integration.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["otobitz_integration.utils.before_request"]
# after_request = ["otobitz_integration.utils.after_request"]

# Job Events
# ----------
# before_job = ["otobitz_integration.utils.before_job"]
# after_job = ["otobitz_integration.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"otobitz_integration.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

