# Copyright (c) 2026, Otoexpert and contributors
# For license information, please see license.txt

"""Small shared helpers used by every sync_*.py module.

None of the 28 OtoBitz endpoints has a dedicated "list of branches" call -
`kodecabang`/`namacabang` just show up as extra fields on several master-data
records (teknisi, supplier, sparepart, pekerjaanluar). So instead of a
standalone `sync_branches.py`, branches are upserted lazily via
`get_or_create_branch()` the first time a given branch code is seen, from
whichever sync function encounters it.
"""

import re
from contextlib import contextmanager

import frappe
from erpnext.controllers.accounts_controller import get_taxes_and_charges
from frappe.utils import cint, flt, getdate
from otobitz_integration.purchase_order import submit_approved

_MONTH_NAMES = [
	"", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
	"Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

# Placeholder "author" for every document this sync creates (mirrors Odoo's
# OdooBot on the source side) - distinguishes synced records from ones a
# human actually built in Desk, where custom_salesperson instead defaults to
# whoever is logged in (see the Sales Order-custom_salesperson Property
# Setter's default="__user").
IMOGIBOT_USER = "imogibot@otobitz.local"

# Frappe's document-name validator rejects these (frappe/model/naming.py).
_NAME_UNSAFE_RE = re.compile(r"[<>]+")
# frappe.utils.validate_phone_number only allows these characters; OtoBitz
# source data uses an en-dash ("021 – 743 0983") which isn't one of them.
_PHONE_UNSAFE_RE = re.compile(r"[^0-9 \+_\-,.*#()]+")

# Guards against the scheduler's hourly tick starting a second run_hourly_sync
# on top of one that's still going (a full run can take well over an hour
# when the upstream API is slow/flaky). The lock is renewed periodically by
# whoever holds it (see renew_sync_lock() calls in orchestrator.py and the
# customer pagination loop) rather than set once with a long fixed TTL - a
# static "assume the worst case" TTL either expires too early and lets a
# second run start anyway (what happened before this was added: two
# processes wrote to the same records concurrently and corrupted several
# hundred of them), or is too long to promptly notice a genuinely dead
# process. A short, renewed TTL gets both right.
SYNC_LOCK_KEY = "otobitz_integration:hourly_sync_running"
SYNC_LOCK_TIMEOUT_SECONDS = 600


def acquire_sync_lock() -> bool:
	if frappe.cache().get_value(SYNC_LOCK_KEY):
		return False
	frappe.cache().set_value(SYNC_LOCK_KEY, "1", expires_in_sec=SYNC_LOCK_TIMEOUT_SECONDS)
	return True


def renew_sync_lock() -> None:
	frappe.cache().set_value(SYNC_LOCK_KEY, "1", expires_in_sec=SYNC_LOCK_TIMEOUT_SECONDS)


def release_sync_lock() -> None:
	frappe.cache().delete_value(SYNC_LOCK_KEY)


@contextmanager
def sync_lock_guard(label: str = "manual operation"):
	"""Use this in every one-off/manual script that creates or modifies
	OtoBitz-synced documents (a backfill, a bulk retry, a bulk cleanup) -
	it holds the exact same lock run_hourly_sync() itself respects (see
	orchestrator.py's acquire_sync_lock() call), so the regular hourly sync
	can never start while a manual operation is still running against the
	same records.

	This exists because of a real incident: a manual Jan-Sep cleanup script
	that only called renew_sync_lock() (which just refreshes an existing
	lock's TTL - it does NOT itself keep the scheduler out) ran at the same
	time as the hourly sync, and both wrote to the same Sales
	Invoices/Payment Entries concurrently - ERPNext's own optimistic-locking
	check caught the collision as "(1020, Record has changed since last read
	in table 'tabCompany')", which then cascaded into Sales Orders failing
	to delete because their (still-present) Sales Invoice blocked it.

	Raises instead of silently proceeding unprotected if the hourly sync
	already holds the lock - a manual script that can't get exclusive access
	should wait and retry, not run alongside the thing it would collide
	with. Call renew_sync_lock() periodically from inside a long-running
	loop in the `with` block, same as the hourly sync's own steps do, so the
	lock's TTL doesn't lapse mid-operation."""
	if not acquire_sync_lock():
		frappe.throw(
			f"OtoBitz hourly sync is currently running - can't start {label} until it finishes "
			f"(lock expires after {SYNC_LOCK_TIMEOUT_SECONDS}s of inactivity either way). Try again shortly."
		)
	try:
		yield
	finally:
		release_sync_lock()


def sane_int(value, *, min_value: int, max_value: int) -> int | None:
	"""Clamp-or-drop guard for numeric fields OtoBitz occasionally sends a
	wildly implausible value for (a garbage odometer reading of 82391194093
	km is the confirmed real example - see get_or_create_vehicle()). Returns
	None (meaning: don't set this field at all) rather than guessing a
	"corrected" value, so a bad upstream number never silently turns into a
	different-but-still-wrong one - the field is just left blank, same
	"don't guess, don't crash" stance as clean_or_none() elsewhere here."""
	value = cint(value)
	if min_value <= value <= max_value:
		return value
	return None


def as_bool(value) -> int:
	"""OtoBitz sends booleans as the strings "t"/"f" (raw Postgres booleans)."""
	return 1 if str(value).strip().lower() in ("t", "true", "1") else 0


def clean(value) -> str | None:
	if value is None:
		return None
	value = str(value).strip()
	return value or None


# OtoBitz uses these as a "no value" placeholder across several fields
# (npwp, email, ...) instead of leaving the field empty.
_PLACEHOLDER_VALUES = {"-", "."}


def clean_or_none(value) -> str | None:
	"""Like clean(), but also treats OtoBitz's "-"/"." placeholder strings as
	no value."""
	value = clean(value)
	return None if value in _PLACEHOLDER_VALUES else value


def looks_garbled(value) -> bool:
	"""True if `value` has the shape OtoBitz's `nama` has occasionally sent
	instead of a real customer name (confirmed on 9 live Customers on
	2026-11-11: e.g. "q6. fF6 HAvd6 jTFbAAeA6" in place of "PT. HRC PRIMA
	SEJAHTERA") - punctuation/word boundaries preserved, letters inside each
	word randomized with digits mixed in. A real Indonesian person/company
	name never mixes a letter and a digit within the same word, so that's
	the cheap, reliable tell. Used to skip writing `nama` over an existing
	customer_name rather than silently overwriting good data with this."""
	value = clean(value)
	if not value:
		return False
	return any(
		any(c.isdigit() for c in word) and any(c.isalpha() for c in word) for word in value.split()
	)


_NPWP_RE = re.compile(r"^\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}$")


def valid_npwp_or_none(value) -> str | None:
	"""clean_or_none(), and additionally drops anything not shaped like a
	real NPWP (NN.NNN.NNN.N-NNN.NNN) - the same OtoBitz incident that
	garbles `nama` (see looks_garbled()) garbles `npwp` the same way, e.g.
	"nV.lB6.UqY.i-yzW.L2J" in place of "01.643.644.6-027.000": punctuation
	kept, digits replaced with letters. A real NPWP is 15 digits in that
	exact grouping, so anything else is rejected rather than written over
	a good tax_id."""
	value = clean_or_none(value)
	if value is None or not _NPWP_RE.match(value):
		return None
	return value


def clean_email(value) -> str | None:
	"""clean_or_none(), and additionally drops anything that isn't even
	shaped like an email - frappe.utils.validate_email_address rejects it
	outright and would otherwise abort the whole row."""
	value = clean_or_none(value)
	if value is None or "@" not in value:
		return None
	return value


def safe_name(value) -> str | None:
	"""Strip characters Frappe's document-name validator rejects ('<', '>')."""
	value = clean(value)
	if value is None:
		return None
	return _NAME_UNSAFE_RE.sub("", value).strip() or None


def clean_phone(value) -> str | None:
	"""Normalize a raw OtoBitz phone/fax string to something
	frappe.utils.validate_phone_number will accept, instead of letting a
	messily-formatted number (en-dashes, stray text) abort a whole batch."""
	value = clean(value)
	if value is None:
		return None
	value = _PHONE_UNSAFE_RE.sub("-", value).strip(" -")
	return value or None


# Checked top to bottom, first match wins. Keep these aligned with reality,
# not aspiration: each pattern here was lifted from an actual recurring
# error_message seen in "OtoBitz Failed Sync", not guessed up front - add a
# new one only once the same raw message has actually shown up grouped under
# "Lainnya" a meaningful number of times.
_ERROR_CATEGORY_PATTERNS = [
	("Qty desimal ditolak oleh UOM", "cannot be a fraction"),
	("Mode of Payment belum ada akun Cash/Bank", "Please set default Cash or Bank account in Mode of Payment"),
	("Sales Invoice belum ada saat sync payment", "No Sales Invoice found for nofaktur"),
	("Belum ada Approval Setting untuk Cost Center", "No active Approval Setting with a purchase"),
	("Race condition penomoran Series", "Record has changed since last read"),
	("Item tidak bisa di-resolve dari WO", "No resolvable Items for Work Order"),
	("Customer tidak ditemukan berdasarkan nama", "No Customer found matching name"),
]
_ACCOUNT_ROW_RE = re.compile(r"Could not find Row #\d+: Account:")


def categorize_error(error_message: str | None) -> str:
	"""Collapse a raw error_message into one of a fixed set of human-readable
	categories, so "OtoBitz Failed Sync" rows that are really the same root
	cause - just with a different row number/quantity/account name baked into
	the text - group together under Group By instead of each counting as its
	own one-off problem."""
	if not error_message:
		return "Lainnya"
	for category, needle in _ERROR_CATEGORY_PATTERNS:
		if needle in error_message:
			return category
	if _ACCOUNT_ROW_RE.search(error_message):
		return "Account tidak ditemukan/salah konfigurasi"
	return "Lainnya"


def log_failed_sync(endpoint: str, record_key: str, error_message: str, raw_data) -> None:
	"""Record (or update) one row in the "OtoBitz Failed Sync" retry queue for
	a record a sync function couldn't process this run.

	`raw_data` is whatever was being synced (the single row dict most
	endpoints pass around, or the list of line-item rows sync_service_orders
	groups per WO) - stored as JSON so a later manual retry can re-run the
	exact same per-record sync function directly against it, without
	re-fetching from the OtoBitz API (which may not even return this record
	again once it's rolled out of the sync's rolling date window). Upserted
	by endpoint+record_key so repeat hourly failures for the same record
	update one row (bumping attempt_count) instead of piling up duplicates -
	this function is the only place that creates OtoBitz Failed Sync rows,
	and resolve_failed_sync() is the only place that removes them, so the
	queue always reflects exactly what's still actually broken."""
	import json

	dedup_key = f"{endpoint}|{record_key}"
	existing = frappe.db.get_value("OtoBitz Failed Sync", {"dedup_key": dedup_key})
	now = frappe.utils.now_datetime()
	category = categorize_error(error_message)
	if existing:
		doc = frappe.get_doc("OtoBitz Failed Sync", existing)
		doc.attempt_count = (doc.attempt_count or 0) + 1
		doc.last_attempt_at = now
		doc.error_message = error_message
		doc.error_category = category
		doc.raw_data = json.dumps(raw_data, default=str, ensure_ascii=False)
		doc.save(ignore_permissions=True)
	else:
		doc = frappe.new_doc("OtoBitz Failed Sync")
		doc.dedup_key = dedup_key
		doc.endpoint = endpoint
		doc.record_key = record_key
		doc.attempt_count = 1
		doc.first_failed_at = now
		doc.last_attempt_at = now
		doc.error_message = error_message
		doc.error_category = category
		doc.raw_data = json.dumps(raw_data, default=str, ensure_ascii=False)
		doc.insert(ignore_permissions=True)


def resolve_failed_sync(endpoint: str, record_key: str) -> None:
	"""Remove a record from the retry queue once it's synced successfully -
	called on the success path of every sync function that also calls
	log_failed_sync() on failure, so a record that failed once but goes
	through fine on a later hourly pass (or a manual retry) doesn't linger
	in the queue forever. A no-op (not an error) if it was never queued."""
	dedup_key = f"{endpoint}|{record_key}"
	existing = frappe.db.get_value("OtoBitz Failed Sync", {"dedup_key": dedup_key})
	if existing:
		frappe.delete_doc("OtoBitz Failed Sync", existing, ignore_permissions=True, force=True)


def ensure_imogibot_user() -> str:
	"""Get-or-create the Imogibot system user (see IMOGIBOT_USER) - called from
	install.after_app_install so a fresh site has it before the first sync
	run, and safe to call again from anywhere since it's a no-op once created."""
	if not frappe.db.exists("User", IMOGIBOT_USER):
		user = frappe.new_doc("User")
		user.email = IMOGIBOT_USER
		user.first_name = "Imogibot"
		user.user_type = "System User"
		user.send_welcome_email = 0
		user.insert(ignore_permissions=True)
	return IMOGIBOT_USER


def resolve_supplier(kodesupplier: str | None) -> str | None:
	"""masterdata_orderparts/masterdata_orderpekerjaanluar/masterdata_oppnt
	all call this field `kodesupplier`, but it can land in either of two
	separate Supplier ID namespaces this integration tracks -
	custom_otobitz_supplier_no (from masterdata_supplier's own `nomor` -
	see sync_suppliers.sync_suppliers()) or custom_otobitz_vendor_code
	(from masterdata_vendor's own `kode` - see sync_suppliers.sync_vendors()).
	Confirmed live: masterdata_oppnt's kodesupplier values ("VD401", "105",
	"112FTM01", ...) only ever matched the SECOND of those (e.g. "112FTM01"
	resolved to "CARVIO MITRA PARTINDO", exactly the supplier this
	endpoint's own module docstring already names as a real example) -
	left 21 Purchase Orders stuck in OtoBitz Failed Sync for weeks even
	though the Supplier itself already existed, just not found by the ONLY
	field each PO-sync module's own lookup checked. Tries supplier_no
	first since that's the more common case (masterdata_orderparts/
	masterdata_orderpekerjaanluar's own kodesupplier values already
	resolved fine against it), falling back to vendor_code rather than
	assuming which namespace any given endpoint's value belongs to."""
	kodesupplier = clean(kodesupplier)
	if not kodesupplier:
		return None
	return frappe.db.get_value(
		"Supplier", {"custom_otobitz_supplier_no": kodesupplier}
	) or frappe.db.get_value("Supplier", {"custom_otobitz_vendor_code": kodesupplier})


def get_or_create_branch(kode: str | None, nama: str | None) -> str | None:
	kode = clean(kode)
	nama = clean(nama)
	if not kode or not nama:
		return None

	existing = frappe.db.get_value("Branch", {"custom_otobitz_branch_code": kode})
	if existing:
		if frappe.db.get_value("Branch", existing, "branch") != nama:
			frappe.db.set_value("Branch", existing, "branch", nama, update_modified=False)
		return existing

	branch = frappe.new_doc("Branch")
	branch.branch = nama
	branch.custom_otobitz_branch_code = kode
	branch.insert(ignore_permissions=True, ignore_mandatory=True)
	return branch.name


def find_employee_by_teknisi_code(kode: str | None) -> str | None:
	"""Employee pemilik kode teknisi OtoBitz.

	Satu orang bisa punya beberapa kode (satu per outlet), tersimpan di tabel `custom_otobitz_teknisi_codes`
	(OtoBitz Technician Code). Dicari di tabel itu dulu, lalu di field lama `custom_otobitz_teknisi_code`
	(untuk situs yang patch salinnya belum jalan).
	"""
	kode = clean(kode)
	if not kode:
		return None
	if frappe.db.table_exists("OtoBitz Technician Code"):
		parent = frappe.db.get_value(
			"OtoBitz Technician Code", {"kode": kode, "parenttype": "Employee"}, "parent"
		)
		if parent:
			return parent
	return frappe.db.get_value("Employee", {"custom_otobitz_teknisi_code": kode})


def get_or_create_customer_address(customer: str, alamat: str | None) -> str | None:
	"""Get-or-create a billing+shipping Address for `customer` from OtoBitz's
	free-text `alamat` field - the caller assigns the returned name to a
	Sales Order/Invoice's own `customer_address`/`shipping_address_name`
	directly (same gap `get_or_create_vehicle()`'s own fields fall into on a
	doc built from Python: Frappe's own `Dynamic Link` auto-fill only kicks
	in on an interactive form change). Without any Address at all linked to
	a Customer, those two fields sit empty and ERPNext's own display falls
	back to showing the Customer's bare name in that slot instead of a real
	street address - reported as "Invoice/Delivery Address otomatis isinya
	nama customer".

	One Address per Customer (same shape OtoBitz itself has - one
	`alamat` string per `customerid`), reused and kept in sync if `alamat`
	changes on a later Work Order, not recreated each time."""
	alamat = clean(alamat)
	if not customer or not alamat:
		return None

	existing = frappe.db.get_value(
		"Dynamic Link",
		{"link_doctype": "Customer", "link_name": customer, "parenttype": "Address"},
		"parent",
	)
	if existing:
		if frappe.db.get_value("Address", existing, "address_line1") != alamat:
			frappe.db.set_value("Address", existing, "address_line1", alamat, update_modified=False)
		return existing

	address = frappe.new_doc("Address")
	address.address_title = customer
	address.address_type = "Billing"
	address.address_line1 = alamat
	address.city = "-"
	address.country = frappe.db.get_default("country") or "Indonesia"
	address.is_primary_address = 1
	address.is_shipping_address = 1
	address.append("links", {"link_doctype": "Customer", "link_name": customer})
	address.insert(ignore_permissions=True, ignore_mandatory=True)
	return address.name


def get_or_create_vehicle(
	norangka: str | None,
	*,
	nopolisi: str | None = None,
	nomesin: str | None = None,
	customer: str | None = None,
	vehicle_type: str | None = None,
	vehicle_color: str | None = None,
	tahunpembuatan: str | None = None,
	odometer=None,
) -> str | None:
	"""Get-or-create an OtoBitz Vehicle, refreshing the fields that change
	over a vehicle's life (owner, odometer) on every call - unlike most
	get_or_create_* helpers here this one is expected to be updated
	repeatedly as the same vehicle comes back on later Work Orders."""
	norangka = clean(norangka)
	if not norangka:
		return None

	# last_odometer is an Int (32-bit) field, and OtoBitz occasionally sends a
	# garbage value nowhere near a real car's reading (e.g. 82391194093 km -
	# likely a source-side data glitch, not a unit mixup) that overflows it
	# and throws, taking down the whole Work Order sync over one cosmetic
	# field. A real car's odometer realistically never exceeds ~2,000,000 km
	# (well past any passenger vehicle's practical lifetime), so anything
	# beyond that is treated as garbage, not a very-high-mileage vehicle.
	odometer = sane_int(odometer, min_value=1, max_value=2_000_000)

	# tahunpembuatan (manufacture year) is stored as a Data field (not typed
	# as Int, so it can't overflow a column the way odometer did), but the
	# same class of garbage-value risk applies - bounded to a plausible
	# range (no production car predates ~1970) rather than passed through
	# unchecked.
	tahun = sane_int(tahunpembuatan, min_value=1970, max_value=frappe.utils.now_datetime().year + 1)

	values = {
		"nopolisi": clean(nopolisi),
		"nomesin": clean(nomesin),
		"customer": customer,
		"vehicle_type": vehicle_type,
		"vehicle_color": vehicle_color,
		"tahunpembuatan": str(tahun) if tahun else None,
		"last_odometer": odometer,
	}
	values = {k: v for k, v in values.items() if v is not None}

	# any owner change this upsert makes is recorded in the vehicle's owner history as coming from the sync
	frappe.flags.owner_source = "Sinkronisasi"
	try:
		name, _, _ = upsert("OtoBitz Vehicle", {"norangka": norangka}, values, ignore_mandatory=True)
	finally:
		frappe.flags.owner_source = None
	return name


def set_period_fields(doc, date_value) -> None:
	"""Stamp `custom_tahun`/`custom_bulan` (Int year, Indonesian month name) on
	a doc from a date value - these exist purely so Report View's native Group
	By control can group by year/month. It only supports exact-date buckets
	for an actual Date field (one group per calendar day), not year/month
	aggregation, so grouping by a real month or year needs its own plain
	Int/Select field instead."""
	if not date_value:
		return
	d = getdate(date_value)
	doc.custom_tahun = d.year
	doc.custom_bulan = _MONTH_NAMES[d.month]


def sync_so_payment_status(si_name: str) -> None:
	"""Mirror a fully-paid Sales Invoice onto its linked Sales Order(s) as a
	"Paid" status.

	Every Sales Order synced from OtoBitz has `skip_delivery_note` set, since
	this integration never creates a Delivery Note (OtoBitz owns physical
	stock itself) - without that, ERPNext's own per_delivered-based status
	logic leaves every one of these orders permanently flagged "Overdue" the
	moment their delivery date passes, regardless of payment. That alone
	stops the false "Overdue", but it doesn't surface payment status, which
	ERPNext only tracks at the Invoice level, not the Order level. "Paid" is
	a custom status option (see the Sales Order-status-options Property
	Setter) that this function sets directly once the linked Invoice's
	outstanding_amount hits zero, as the closest match to what the order
	actually is at that point - not a native ERPNext document state."""
	outstanding, docstatus = frappe.db.get_value(
		"Sales Invoice", si_name, ["outstanding_amount", "docstatus"]
	)
	if docstatus != 1 or flt(outstanding) > 0:
		return

	so_names = frappe.get_all(
		"Sales Invoice Item",
		filters={"parent": si_name, "sales_order": ["is", "set"]},
		pluck="sales_order",
		distinct=True,
	)
	for so_name in so_names:
		status, so_docstatus = frappe.db.get_value("Sales Order", so_name, ["status", "docstatus"])
		if so_docstatus == 1 and status not in ("Paid", "Cancelled", "Closed"):
			frappe.db.set_value("Sales Order", so_name, "status", "Paid", update_modified=False)


def resolve_branch_cost_center(company: str, kode_cabang: str | None) -> str | None:
	"""OtoBitz's `kode_cabang` ("003", "101", ... or "AIO" for Head Office)
	maps 1:1 onto a Cost Center already created under this Company, named
	"{company_abbr}{kode_cabang} - {company_abbr}" (e.g. "AIO003 - AIO") -
	except "AIO" itself (Head Office/no specific branch), which maps to the
	Company's own default "Main - {abbr}" Cost Center instead. Verified
	against every branch code actually in use (otoexpert.imogi.co.id,
	2026-10-29): each one already has a matching Cost Center, no gaps.

	Shared by both Sales Order/Invoice items (sync_service_orders.py, where
	this was first written - leaving no cost_center at all let ERPNext's own
	`default: ":Company"` on the field silently fill in the Company's
	default Cost Center on every line regardless of which branch a Work
	Order actually came from) and Purchase Order items (create_purchase_order()
	below - its PO items had the same "no cost_center at all" gap, which on
	this site surfaces as a hard failure rather than a silent wrong value:
	Purchase Order approval here requires resolving an actual Cost Center to
	find a matching Approval Setting rule, and a blank one has none to find
	- confirmed live, error "No active Approval Setting with a purchase
	(RFQ/PO) line for Cost Center (none) or a group above it", 81 queued
	masterdata_orderparts/masterdata_orderpekerjaanluar rows stuck in
	OtoBitz Failed Sync for exactly this reason)."""
	kode_cabang = clean(kode_cabang)
	abbr = frappe.db.get_value("Company", company, "abbr")
	if not abbr:
		return None
	if not kode_cabang or kode_cabang.upper() == abbr.upper():
		return frappe.db.get_value("Company", company, "cost_center")
	candidate = f"{abbr}{kode_cabang} - {abbr}"
	if frappe.db.exists("Cost Center", candidate):
		return candidate
	return None


def create_purchase_order(
	*,
	order_number: str,
	company: str,
	supplier: str,
	transaction_date,
	items: list[dict],
	branch: str | None = None,
	kode_cabang: str | None = None,
	sales_order: str | None = None,
	taxes_and_charges_template: str | None = None,
	source_document: str | None = None,
):
	"""Shared builder for both masterdata_orderparts and
	masterdata_orderpekerjaanluar - both are a Purchase Order to a Supplier,
	just with a slightly different `detail` row shape upstream (see each
	sync module's own row-to-item mapping). No stock impact either way
	(submitting a Purchase Order alone never touches Item quantities -
	that only happens on a Purchase Receipt, which this integration never
	creates, consistent with OtoBitz owning physical stock).

	source_document: only masterdata_orderpekerjaanluar passes this (its own
	`nomor`, the "GL..." code) - confirmed against OtoBitz's live Odoo that
	Source Document on a Purchase Order is only ever populated for orders
	that came from Pekerjaan Luar, never from Order Parts (that source
	doesn't carry an equivalent reference).

	kode_cabang: resolved to a Cost Center via resolve_branch_cost_center()
	and stamped onto every item - see that function's own docstring for why
	this is required here, not just nice-to-have."""
	po = frappe.new_doc("Purchase Order")
	po.company = company
	po.supplier = supplier
	po.transaction_date = transaction_date
	po.schedule_date = transaction_date
	po.custom_otobitz_order_number = order_number
	if branch:
		po.custom_otobitz_branch = branch
	if sales_order:
		po.custom_otobitz_sales_order = sales_order
	if source_document:
		po.custom_source_document = source_document
	set_period_fields(po, transaction_date)

	cost_center = resolve_branch_cost_center(company, kode_cabang)
	for item in items:
		if cost_center:
			item["cost_center"] = cost_center
		po.append("items", item)

	if not po.items:
		frappe.throw(f"No resolvable Items for order {order_number}")

	if taxes_and_charges_template:
		po.taxes_and_charges = taxes_and_charges_template
		po.set("taxes", [])
		po.extend("taxes", get_taxes_and_charges("Purchase Taxes and Charges Template", taxes_and_charges_template))

	po.insert(ignore_permissions=True, ignore_mandatory=True)
	# approved at once, no approver asked (like Odoo's OdooBot POs)
	submit_approved(po)
	# This integration never creates a Purchase Receipt or Purchase Invoice
	# for these (OtoBitz owns that process) - left alone, ERPNext's own
	# per_received/per_billed status logic would leave every single one of
	# these permanently stuck showing "To Receive and Bill", as if still
	# awaiting action on our side. "Closed" is PO's own native terminal
	# status (a plain self.status == "Closed" check, independent of
	# received/billed %) - the correct native fit here, not a custom
	# status like Sales Order's "Paid" needed.
	frappe.db.set_value("Purchase Order", po.name, "status", "Closed", update_modified=False)
	return po.name


def log_so_detail_rows(rows: list[dict], endpoint: str = "otoxpertsoandpartnondecrypt") -> int:
	"""Archive every raw `otoxpertsoandpart` line item into `OtoBitz SO Detail`,
	one row in, one row out - no grouping by `nomorwo`, no dependency on
	whether the matching Sales Order/Invoice was actually created.

	This is a pure log, decoupled from the business documents built from the
	same rows in sync_service_orders.py: a WO that gets skipped there (no
	resolvable customer, no resolvable items, cancelled, whatever) still shows
	up here exactly as OtoBitz sent it, because the archive's whole purpose is
	to answer "what did OtoBitz actually say" independent of how the
	downstream documents turned out. Dedup/upsert key is `nomorwo + kodereferensi`
	(one Work Order's rows are always distinct per item code - see the
	masterdata_sparepart-style flat-join notes in sync_service_orders.py) so a
	re-fetch of the same window (the sync's own overlap days, or a manual
	re-run) updates the existing row in place instead of duplicating it.

	Every individual item/status row is still archived exactly as before -
	none of that fidelity is lost. On top of that, one extra `is_wo_summary_row`
	row per (`nomorwo`, `nofaktur`) item group is upserted (see
	_upsert_wo_summary_row() below) so the List View - restricted to
	`is_wo_summary_row=1` rows by get_permission_query_conditions() in
	otobitz_so_detail.py - shows exactly one row per Work Order/invoice
	attempt instead of one per raw item. A "BATAL INVOICE" status row doesn't
	need one of these: it's already 1-per-key on its own, so it's flagged
	`is_wo_summary_row=1` directly instead."""
	import json

	logged = 0
	summary_groups: set[tuple[str, str]] = set()
	for row in rows:
		nomorwo = clean(row.get("nomorwo"))
		if not nomorwo:
			continue
		kodereferensi = clean(row.get("kodereferensi"))
		nofaktur = clean(row.get("nofaktur"))
		if kodereferensi:
			dedup_key = f"{nomorwo}|{kodereferensi}"
		elif nofaktur:
			# A header-only row with no item at all - confirmed live,
			# OtoBitz sends exactly this shape for the "BATAL INVOICE"
			# marker row ahead of the real item rows once an invoice is
			# voided (kodereferensi/namareferensi/harga/qty/subtotal all
			# blank or zero, but nofaktur/statuswo/dpp/ppn/grandtotal
			# still carry that specific invoice attempt's own figures).
			# Previously silently discarded by the `not kodereferensi`
			# check above - archived under its own nofaktur-keyed slot
			# instead, so a cancelled invoice's snapshot stays visible/
			# selectable here too (see otobitz_so_detail.js's status
			# toggle), not just inferable from a Sales Order Comment.
			dedup_key = f"{nomorwo}|STATUS|{nofaktur}"
		else:
			continue
		values = {
			"endpoint": endpoint,
			"nomorwo": nomorwo,
			"nofaktur": nofaktur,
			"tanggal": getdate(row.get("tanggal")) if row.get("tanggal") else None,
			"statuswo": clean(row.get("statuswo")),
			"kode_cabang": clean(row.get("kode_cabang")),
			"namacabang": clean(row.get("namacabang")),
			"teknisi": clean(row.get("teknisi")),
			"customer_name": clean(row.get("nama")),
			"nopolisi": clean(row.get("nopolisi")),
			"kodereferensi": kodereferensi,
			"namareferensi": clean(row.get("namareferensi")) or (None if kodereferensi else "(Baris status - tidak ada item)"),
			"jenisdoc": clean(row.get("jenisdoc")),
			"qty": flt(row.get("qty")),
			"harga": flt(row.get("harga")),
			"discperitem": flt(row.get("discperitem")),
			"subtotal": flt(row.get("subtotal")),
			"grandtotal": flt(row.get("grandtotal")),
			"nilaipenerimaan": flt(row.get("nilaipenerimaan")),
			"sisapiutang": flt(row.get("sisapiutang")),
			"is_wo_summary_row": 0 if kodereferensi else 1,
			"raw_data": json.dumps(row, default=str, ensure_ascii=False),
		}
		values = {k: v for k, v in values.items() if v is not None}
		try:
			upsert("OtoBitz SO Detail", {"dedup_key": dedup_key}, values, ignore_mandatory=True)
			logged += 1
			if kodereferensi and nofaktur:
				summary_groups.add((nomorwo, nofaktur))
		except Exception:
			frappe.log_error(title=f"OtoBitz sync: failed to archive SO Detail row {dedup_key}")

	for nomorwo, nofaktur in summary_groups:
		_upsert_wo_summary_row(nomorwo, nofaktur, endpoint)

	return logged


def _upsert_wo_summary_row(nomorwo: str, nofaktur: str, endpoint: str) -> None:
	"""One extra `OtoBitz SO Detail` row per (`nomorwo`, `nofaktur`) item
	group, flagged `is_wo_summary_row=1` - see log_so_detail_rows()'s own
	docstring above for why this exists. Always recomputed from every
	matching item row currently in the DB (not just whatever subset was in
	the current sync batch), so it stays correct across repeat hourly runs
	and partial re-syncs alike - the same reason get_wo_summary() re-queries
	fresh rather than trusting one call's own rows."""
	import json

	item_rows = frappe.get_all(
		"OtoBitz SO Detail",
		filters={"nomorwo": nomorwo, "nofaktur": nofaktur, "kodereferensi": ["is", "set"]},
		fields=["raw_data"],
		order_by="creation asc",
	)
	parsed = []
	for r in item_rows:
		try:
			parsed.append(json.loads(r.raw_data or "{}"))
		except ValueError:
			continue
	if not parsed:
		return

	header = parsed[0]
	values = {
		"endpoint": endpoint,
		"nomorwo": nomorwo,
		"nofaktur": nofaktur,
		"tanggal": getdate(header.get("tanggal")) if header.get("tanggal") else None,
		"statuswo": clean(header.get("statuswo")),
		"kode_cabang": clean(header.get("kode_cabang")),
		"namacabang": clean(header.get("namacabang")),
		"teknisi": clean(header.get("teknisi")),
		"customer_name": clean(header.get("nama")),
		"nopolisi": clean(header.get("nopolisi")),
		"namareferensi": f"Ringkasan - {len(parsed)} item",
		"subtotal": sum(flt(p.get("subtotal")) for p in parsed),
		"grandtotal": flt(header.get("grandtotal")),
		"nilaipenerimaan": flt(header.get("nilaipenerimaan")),
		"sisapiutang": flt(header.get("sisapiutang")),
		"is_wo_summary_row": 1,
		"raw_data": json.dumps(header, default=str, ensure_ascii=False),
	}
	values = {k: v for k, v in values.items() if v is not None}
	dedup_key = f"{nomorwo}|SUMMARY|{nofaktur}"
	try:
		upsert("OtoBitz SO Detail", {"dedup_key": dedup_key}, values, ignore_mandatory=True)
	except Exception:
		frappe.log_error(title=f"OtoBitz sync: failed to upsert SO Detail summary row {dedup_key}")


@frappe.whitelist()
def backfill_wo_summary_rows() -> dict:
	"""One-off: `is_wo_summary_row` and the per-(nomorwo, nofaktur) summary
	rows only started getting created once this field/mechanism existed -
	every WO archived before that has neither, which would leave it invisible
	in the now is_wo_summary_row=1-only List View (see
	get_permission_query_conditions() in otobitz_so_detail.py). Run once after
	deploying the field; log_so_detail_rows() keeps both correct for every
	WO/invoice synced from here on."""
	frappe.only_for("System Manager")

	frappe.db.sql(
		"""
		update `tabOtoBitz SO Detail`
		set is_wo_summary_row = 1
		where (kodereferensi is null or kodereferensi = '')
		  and ifnull(is_wo_summary_row, 0) = 0
		"""
	)
	frappe.db.commit()

	groups = frappe.db.sql(
		"""
		select distinct nomorwo, nofaktur, endpoint from `tabOtoBitz SO Detail`
		where kodereferensi is not null and kodereferensi != ''
		  and nofaktur is not null and nofaktur != ''
		""",
		as_dict=True,
	)
	for i, g in enumerate(groups):
		_upsert_wo_summary_row(g.nomorwo, g.nofaktur, g.endpoint)
		if i % 200 == 0:
			frappe.db.commit()
	frappe.db.commit()
	return {"groups_processed": len(groups)}


def log_receipt_detail_row(endpoint: str, row: dict) -> bool:
	"""Archive a raw penerimaanuang/pengeluaranuang row into
	`OtoBitz Receipt Detail`, independent of whether the Payment Entry/
	Journal Entry built from it actually got created - same philosophy as
	log_so_detail_rows() above. Dedup/upsert key is `endpoint|nomor` (OtoBitz
	never reuses a receipt number across these two endpoints)."""
	import json

	nomor = clean(row.get("nomor"))
	if not nomor:
		return False
	dedup_key = f"{endpoint}|{nomor}"
	values = {
		"endpoint": endpoint,
		"nomor": nomor,
		"tanggal": getdate(row.get("tanggal")) if row.get("tanggal") else None,
		"status": clean(row.get("status")),
		"kode_cabang": clean(row.get("kode_cabang")),
		"namacabang": clean(row.get("namacabang")),
		"nilai": flt(row.get("nilaipenerimaan") or row.get("nilaipembayaran")),
		"noreferensi": clean(row.get("noreferensi")),
		"paymentmetode": clean(row.get("paymentmetode")),
		"namasupplier": clean(row.get("namasupplier")),
		"kodeaccount": clean(row.get("kodeaccount")),
		"keterangan": clean(row.get("keterangan")) or clean(row.get("memo")),
		"raw_data": json.dumps(row, default=str, ensure_ascii=False),
	}
	values = {k: v for k, v in values.items() if v is not None}
	try:
		upsert("OtoBitz Receipt Detail", {"dedup_key": dedup_key}, values, ignore_mandatory=True)
		return True
	except Exception:
		frappe.log_error(title=f"OtoBitz sync: failed to archive Receipt Detail row {dedup_key}")
		return False


def log_booking_detail_row(allocation_ref: str, nomor: str, row: dict) -> bool:
	"""Archive a raw penerimaanuangmukabooking row into `OtoBitz Booking
	Detail`, independent of whether the Payment Entry built from it actually
	got created - same philosophy as log_so_detail_rows()/
	log_receipt_detail_row() above.

	Dedup/upsert key is `allocation_ref` (noreferensi), NOT `nomor` -
	deliberately different from log_receipt_detail_row()'s own `endpoint|
	nomor` key. One `nomor` here can cover several allocations at once (see
	sync_booking.py's module docstring), and keying the archive on the
	shared `nomor` would upsert every allocation under one receipt into the
	SAME archive row, overwriting it down to whichever one was processed
	last - silently losing the others from the archive even after
	sync_booking.py's own dedup fix correctly creates a Payment Entry for
	each one. (log_receipt_detail_row() has this same latent gap on its own
	`nomor`-only key for penerimaanuang/pengeluaranuang's split-receipt rows -
	not fixed here since it's a separate doctype/call site, flagged as a
	known follow-up.)"""
	import json

	allocation_ref = clean(allocation_ref)
	if not allocation_ref:
		return False
	dedup_key = allocation_ref
	values = {
		"allocation_ref": allocation_ref,
		"nomor": clean(nomor),
		"tanggal": getdate(row.get("tanggal")) if row.get("tanggal") else None,
		"status": clean(row.get("status")),
		"kode_cabang": clean(row.get("kode_cabang")),
		"namacabang": clean(row.get("namacabang")),
		"nilai": flt(row.get("nilaipenerimaan")),
		"namacustomer": clean(row.get("namacustomer")),
		"paymentmetode": clean(row.get("paymentmetode")),
		"keterangan": clean(row.get("keterangan")) or clean(row.get("memo")),
		"raw_data": json.dumps(row, default=str, ensure_ascii=False),
	}
	values = {k: v for k, v in values.items() if v is not None}
	try:
		upsert("OtoBitz Booking Detail", {"dedup_key": dedup_key}, values, ignore_mandatory=True)
		return True
	except Exception:
		frappe.log_error(title=f"OtoBitz sync: failed to archive Booking Detail row {dedup_key}")
		return False


def log_po_detail_row(endpoint: str, nomor: str, row: dict) -> bool:
	"""Archive a raw masterdata_orderparts/masterdata_orderpekerjaanluar/
	masterdata_oppnt order into `OtoBitz PO Detail`, one row per order -
	unlike log_so_detail_rows() this is already keyed 1:1 with the Purchase
	Order it builds (sync_orderparts.py/sync_orderpekerjaanluar.py/
	sync_oppnt.py never group rows by anything), independent of whether
	that Purchase Order actually gets created. Dedup/upsert key is
	`endpoint|nomor`.

	`sumber` is the TAM/Non TAM distinction derived straight from which
	endpoint the row came from - masterdata_orderparts is the only one
	that's an official TAM catalog purchase (supplier "PT. Toyota Astra
	Motor" every time, confirmed live); the other two are both third-party/
	non-TAM suppliers, just for parts (oppnt) vs labor (orderpekerjaanluar)."""
	import json

	if not nomor:
		return False
	dedup_key = f"{endpoint}|{nomor}"
	detail = row.get("detail") or []
	values = {
		"endpoint": endpoint,
		"sumber": "TAM" if endpoint == "masterdata_orderparts" else "Non TAM",
		"nomor": nomor,
		"tanggal": getdate(row.get("tanggal")) if row.get("tanggal") else None,
		"kode_cabang": clean(row.get("kodecabang")),
		"kodesupplier": clean(row.get("kodesupplier")),
		"nomor_so": clean(row.get("nomor_so")),
		"item_count": len(detail),
		"raw_data": json.dumps(row, default=str, ensure_ascii=False),
	}
	values = {k: v for k, v in values.items() if v is not None}
	try:
		upsert("OtoBitz PO Detail", {"dedup_key": dedup_key}, values, ignore_mandatory=True)
		return True
	except Exception:
		frappe.log_error(title=f"OtoBitz sync: failed to archive PO Detail row {dedup_key}")
		return False


@frappe.whitelist()
def backfill_po_detail_sumber() -> dict:
	"""One-off: `sumber` only started getting set by log_po_detail_row()
	once this field existed - every OtoBitz PO Detail row archived before
	that is stuck blank. Derived purely from each row's own `endpoint`
	(same rule log_po_detail_row() uses), so this never needs the OtoBitz
	API - a straight SQL-level backfill, not a per-row .save()."""
	frappe.only_for("System Manager")
	frappe.db.sql(
		"""
		update `tabOtoBitz PO Detail`
		set sumber = case when endpoint = 'masterdata_orderparts' then 'TAM' else 'Non TAM' end
		where ifnull(sumber, '') = ''
		"""
	)
	fixed = frappe.db.sql(
		"select count(*) from `tabOtoBitz PO Detail` where ifnull(sumber, '') != ''"
	)[0][0]
	frappe.db.commit()
	return {"fixed": fixed}


def get_or_create_uom(uom_name: str | None) -> str:
	uom_name = clean(uom_name) or "Nos"
	if not frappe.db.exists("UOM", uom_name):
		uom = frappe.new_doc("UOM")
		uom.uom_name = uom_name
		uom.insert(ignore_permissions=True, ignore_mandatory=True)
	return uom_name


def get_or_create_item_group(item_group: str) -> str:
	if not frappe.db.exists("Item Group", item_group):
		group = frappe.new_doc("Item Group")
		group.item_group_name = item_group
		group.parent_item_group = "All Item Groups"
		group.is_group = 0
		group.insert(ignore_permissions=True, ignore_mandatory=True)
	return item_group


def upsert(
	doctype: str,
	filters: dict,
	values: dict,
	*,
	ignore_mandatory: bool = False,
	create_only_fields: set[str] | None = None,
) -> tuple[str, bool, bool]:
	"""Idempotent get-or-create/update, mirroring the `frappe.db.exists(...)`
	guard used by erpnext's `frappe_crm_api.create_customer`.

	Skips the write entirely when nothing actually changed, so an hourly
	re-sync of unchanged upstream data doesn't bump `modified` on every
	record. Returns `(docname, created, updated)`.

	`create_only_fields` are set on insert but never re-compared/re-set on an
	update, even if the caller's `values` disagrees with what's stored. Item's
	`stock_uom` is the reason this exists: re-setting it to a value Python
	considers equal but that doesn't survive a round pythontrip->DB->Python
	identically (observed with mixed-case "Pcs"/"PCS" across OtoBitz branches
	for the same part) still flips `has_value_changed("stock_uom")`, which
	makes ERPNext's Item.validate() wipe and re-append the UOM conversion
	table - on enough repeat hourly runs that turns into N duplicate rows and
	a hard validation error. A field that practically never needs to change
	post-creation is safer left untouched on updates entirely.
	"""
	create_only_fields = create_only_fields or set()
	name = frappe.db.get_value(doctype, filters)
	if name:
		doc = frappe.get_doc(doctype, name)
		changed = False
		for fieldname, value in values.items():
			if fieldname in create_only_fields:
				continue
			if doc.get(fieldname) != value:
				doc.set(fieldname, value)
				changed = True
		if changed:
			doc.save(ignore_permissions=True)
		return name, False, changed

	doc = frappe.new_doc(doctype)
	doc.update(filters)
	doc.update(values)
	try:
		doc.insert(ignore_permissions=True, ignore_mandatory=ignore_mandatory)
	except frappe.DuplicateEntryError:
		# Two source rows produced the same free-text name (e.g. two vendors
		# both literally called "HENRI FITRIADI"). Disambiguate with the
		# lookup key rather than losing one of the two records.
		disambiguator = next(iter(filters.values()))
		doc.name = f"{doc.name} - {disambiguator}"
		doc.flags.name_set = True
		doc.insert(ignore_permissions=True, ignore_mandatory=ignore_mandatory)
	return doc.name, True, False


def upsert_safe(
	doctype: str,
	filters: dict,
	values: dict,
	*,
	ignore_mandatory: bool = False,
	create_only_fields: set[str] | None = None,
) -> tuple[str | None, bool, bool, bool]:
	"""`upsert()`, but catches any exception (bad data ERPNext's own
	validation rejects, an unexpected name collision, ...) and logs it
	instead of raising, so one malformed row never aborts the rest of a
	large batch. Returns `(docname, created, updated, failed)`."""
	try:
		name, created, updated = upsert(
			doctype, filters, values, ignore_mandatory=ignore_mandatory, create_only_fields=create_only_fields
		)
		return name, created, updated, False
	except Exception:
		frappe.log_error(title=f"OtoBitz sync: failed to upsert {doctype} {filters}")
		return None, False, False, True
