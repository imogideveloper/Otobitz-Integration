// User form: its buttons in one "Actions" dropdown, as the auto_trust site's user.js (90159ab; user 2026-12-01:
// "headernya rame banget, semuanya dimasukin ke action aja"). Frappe's "Permissions" and "Password" groups,
// "Create User Email", "Impersonate" and any other app's button: every custom button of this form goes into
// "Actions", in the order Frappe adds them. What each button does is unchanged.
const OTO_USER_ACTIONS = () => __("Actions");

frappe.ui.form.on("User", {
	setup(frm) {
		if (frm._oto_one_dropdown) return;
		frm._oto_one_dropdown = true;
		const add = frm.add_custom_button.bind(frm);
		frm.add_custom_button = (label, click) => add(label, click, OTO_USER_ACTIONS());
	},
});
