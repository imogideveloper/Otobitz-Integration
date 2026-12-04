"""Sub-Contract seperti Odoo (user 2026-12-05): tandai item Jasa OPL yang sudah ada, lalu Sales Order yang memuatnya.

Item OPL = item dari masterdata_pekerjaanluar: kode JP0xxx (sama dengan kategori "JASA OPL" di Odoo: 45 JP0xxx + AIR-ACCU)
atau item OtoBitz Service yang punya harga beli (hanya sync_pekerjaanluar yang mengisi custom_otobitz_last_cogs untuk jasa).
SO diisi lewat SQL (termasuk yang sudah submit), tanpa mengubah modified."""

import frappe


def execute():
	frappe.db.sql(
		"""update tabItem set custom_is_opl = 1
		where item_group = 'OtoBitz Service' and (name like 'JP%%' or ifnull(custom_otobitz_last_cogs, 0) > 0)"""
	)
	frappe.db.sql(
		"""update `tabSales Order` so set so.custom_is_subcontract = exists (
			select 1 from `tabSales Order Item` soi join tabItem i on i.name = soi.item_code
			where soi.parent = so.name and i.custom_is_opl = 1)"""
	)
