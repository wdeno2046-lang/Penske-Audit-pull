import csv
import json
import logging
import requests
from urllib.parse import urlencode

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')

baseUrl = 'https://app.renaissant.com/api'  # TODO: set actual base URL

headers = {
    'Authorization': 'ApiKey Mzk=.JGFyZ29uMmlkJHY9MTkkbT0xNjM4NCx0PTIscD0xJGhFc1U4MXhPNkFUdHo4R0ZhZ0tCOHckT0JRWU5rY2FweTZCVXBsQWZlRlZ5c0d3a3J3M0dUcXFWZExidEZuOVR1VQ', # New Balance
    'Content-type': 'application/json',
    'Accept': 'application/json'
}

#'Authorization': 'ApiKey Mzk=.JGFyZ29uMmlkJHY9MTkkbT0xNjM4NCx0PTIscD0xJGhFc1U4MXhPNkFUdHo4R0ZhZ0tCOHckT0JRWU5rY2FweTZCVXBsQWZlRlZ5c0d3a3J3M0dUcXFWZExidEZuOVR1VQ', # New Balance
#'Authorization': 'ApiKey MzM0.JGFyZ29uMmlkJHY9MTkkbT0xNjM4NCx0PTIscD0xJFRva013dXh5Q1JYRzhORWtkUGQ4Q1EkUUJaNm01Si9GTGl1RERzZ1V1TklFSUZRQ0llUVBHMExKVFE0WWxFYVNwcw', # Hazelton

tenantId = 2
#tenantId = 5


def getJuneCheckedInLoads(tenantId, headers):
    """Page through all loads checked in during June 2026 (America/Chicago)."""
    q = ("( checkInDateTime >= date('2026-06-01', 'America/Chicago') "
         "and checkInDateTime < date('2026-07-01', 'America/Chicago') )")

    loads = []
    page = 0
    pageSize = 100

    while True:
        query_params = {'q': q, 'page': page, 'pageSize': pageSize}
        url = f'{baseUrl}/tenant/{tenantId}/load?' + urlencode(query_params)
        response = requests.get(url, headers=headers)
        data = response.json()
        logging.info(f'Load GET page {page}: total={data.get("total")}')

        content = data.get('content', [])
        loads.extend(content)

        total = data.get('total', 0)
        if (page + 1) * pageSize >= total or not content:
            break
        page += 1

    return loads


def getLoadAudit(tenantId, siteId, loadId, headers):
    url = f'{baseUrl}/tenant/{tenantId}/site/{siteId}/load/{loadId}/audit'
    response = requests.get(url, headers=headers)

    if not response.text:
        logging.warning(f'Empty audit body for load {loadId}')
        return []

    try:
        data = response.json()
    except json.JSONDecodeError:
        logging.warning(f'Non-JSON audit response for load {loadId}')
        return []

    if isinstance(data, dict):
        return data.get('content', [])
    return data


def joinList(val):
    return ', '.join(val) if isinstance(val, list) else ''


def flattenLoad(load):
    """Flatten the original load object into load_* columns."""
    site = load.get('site') or {}
    site_tenant = site.get('tenant') or {}
    workflow = load.get('workflow') or {}
    stage = load.get('stage') or {}
    carrier = load.get('carrier') or {}
    driver = load.get('driver') or {}
    door = load.get('door') or {}
    dock = (door.get('dock') or {}) if door else {}
    warehouse = (dock.get('warehouse') or {}) if dock else {}
    asset = load.get('asset') or {}

    return {
        'load_id': load.get('id'),
        'load_number': load.get('number'),
        'load_altNumbers': joinList(load.get('altNumbers')),
        'load_name': load.get('name'),
        'load_site_id': site.get('id'),
        'load_site_name': site.get('name'),
        'load_tenant_id': site_tenant.get('id'),
        'load_tenant_name': site_tenant.get('name'),
        'load_workflow_id': workflow.get('id'),
        'load_workflow_name': workflow.get('name'),
        'load_workflow_type': workflow.get('type'),
        'load_workflow_direction': workflow.get('direction'),
        'load_stage_id': stage.get('id'),
        'load_stage_name': stage.get('name'),
        'load_appointmentDate': load.get('appointmentDate'),
        'load_appointmentTime': load.get('appointmentTime'),
        'load_bolNumber': load.get('bolNumber'),
        'load_customerName': load.get('customerName'),
        'load_carrier_id': carrier.get('id'),
        'load_carrier_name': carrier.get('name'),
        'load_carrierName': load.get('carrierName'),
        'load_scheduledCarrierName': load.get('scheduledCarrierName'),
        'load_driver_id': driver.get('id'),
        'load_driver_firstName': driver.get('firstName'),
        'load_driver_lastName': driver.get('lastName'),
        'load_driver_cell': driver.get('cell'),
        'load_driver_carrierName': driver.get('carrierName'),
        'load_door_id': door.get('id'),
        'load_door_name': door.get('name'),
        'load_dock_name': dock.get('name'),
        'load_warehouse_name': warehouse.get('name'),
        'load_trailerNumber': load.get('trailerNumber'),
        'load_truckNumber': load.get('truckNumber'),
        'load_asset_id': asset.get('id'),
        'load_asset_number': asset.get('number'),
        'load_asset_type': asset.get('type'),
        'load_vehicleClass': load.get('vehicleClass'),
        'load_arrivalDateTime': load.get('arrivalDateTime'),
        'load_checkInDateTime': load.get('checkInDateTime'),
        'load_checkOutDateTime': load.get('checkOutDateTime'),
        'load_arrivalStatus': load.get('arrivalStatus'),
        'load_driverStatus': load.get('driverStatus'),
        'load_alerts': joinList(load.get('alerts')),
        'load_dwellStart': load.get('dwellStart'),
        'load_dwellEnd': load.get('dwellEnd'),
        'load_tripDetentionMinutes': load.get('tripDetentionMinutes'),
        'load_totalPieceCount': load.get('totalPieceCount'),
        'load_noteCount': load.get('noteCount'),
    }


def flattenAudit(entry):
    """Flatten a single audit entry (with nested user/driver/carrier/door) into audit_* columns."""
    user = entry.get('user') or {}
    driver = entry.get('driver') or {}
    carrier = entry.get('carrier') or {}
    door = entry.get('door') or {}
    dock = (door.get('dock') or {}) if door else {}
    warehouse = (dock.get('warehouse') or {}) if dock else {}
    spot = entry.get('spot') or {}

    return {
        'audit_id': entry.get('id'),
        'audit_loadId': entry.get('loadId'),
        'audit_loadNumber': entry.get('loadNumber'),
        'audit_altNumbers': joinList(entry.get('altNumbers')),
        'audit_createdDate': entry.get('createdDate'),
        'audit_type': entry.get('type'),
        'audit_stage': entry.get('stage'),
        'audit_user_id': user.get('id'),
        'audit_user_login': user.get('login'),
        'audit_user_firstName': user.get('firstName'),
        'audit_user_lastName': user.get('lastName'),
        'audit_user_email': user.get('email'),
        'audit_arrivalDateTime': entry.get('arrivalDateTime'),
        'audit_checkInDateTime': entry.get('checkInDateTime'),
        'audit_checkOutDateTime': entry.get('checkOutDateTime'),
        'audit_shipmentNumbers': entry.get('shipmentNumbers'),
        'audit_billingCode': entry.get('billingCode'),
        'audit_assetId': entry.get('assetId'),
        'audit_assetNumber': entry.get('assetNumber'),
        'audit_assetType': entry.get('assetType'),
        'audit_driver_id': driver.get('id'),
        'audit_driver_firstName': driver.get('firstName'),
        'audit_driver_lastName': driver.get('lastName'),
        'audit_driver_cell': driver.get('cell'),
        'audit_driver_carrierName': driver.get('carrierName'),
        'audit_carrier_id': carrier.get('id'),
        'audit_carrier_name': carrier.get('name'),
        'audit_carrierName': entry.get('carrierName'),
        'audit_scheduledCarrierName': entry.get('scheduledCarrierName'),
        'audit_door_id': door.get('id'),
        'audit_door_name': door.get('name'),
        'audit_dock_name': dock.get('name'),
        'audit_warehouse_name': warehouse.get('name'),
        'audit_spot_id': spot.get('id') if isinstance(spot, dict) else None,
        'audit_spot_name': spot.get('name') if isinstance(spot, dict) else None,
        'audit_stagingLane': entry.get('stagingLane'),
        'audit_stageActionName': entry.get('stageActionName'),
        'audit_stageActionComment': entry.get('stageActionComment'),
        'audit_sameDayAppt': entry.get('sameDayAppt'),
    }


LOAD_FIELDS = [
    'load_id', 'load_number', 'load_altNumbers', 'load_name',
    'load_site_id', 'load_site_name', 'load_tenant_id', 'load_tenant_name',
    'load_workflow_id', 'load_workflow_name', 'load_workflow_type', 'load_workflow_direction',
    'load_stage_id', 'load_stage_name',
    'load_appointmentDate', 'load_appointmentTime', 'load_bolNumber', 'load_customerName',
    'load_carrier_id', 'load_carrier_name', 'load_carrierName', 'load_scheduledCarrierName',
    'load_driver_id', 'load_driver_firstName', 'load_driver_lastName', 'load_driver_cell', 'load_driver_carrierName',
    'load_door_id', 'load_door_name', 'load_dock_name', 'load_warehouse_name',
    'load_trailerNumber', 'load_truckNumber', 'load_asset_id', 'load_asset_number', 'load_asset_type',
    'load_vehicleClass', 'load_arrivalDateTime', 'load_checkInDateTime', 'load_checkOutDateTime',
    'load_arrivalStatus', 'load_driverStatus', 'load_alerts', 'load_dwellStart', 'load_dwellEnd',
    'load_tripDetentionMinutes', 'load_totalPieceCount', 'load_noteCount',
]

AUDIT_FIELDS = [
    'audit_id', 'audit_loadId', 'audit_loadNumber', 'audit_altNumbers', 'audit_createdDate',
    'audit_type', 'audit_stage', 'audit_user_id', 'audit_user_login', 'audit_user_firstName',
    'audit_user_lastName', 'audit_user_email', 'audit_arrivalDateTime', 'audit_checkInDateTime',
    'audit_checkOutDateTime', 'audit_shipmentNumbers', 'audit_billingCode', 'audit_assetId',
    'audit_assetNumber', 'audit_assetType', 'audit_driver_id', 'audit_driver_firstName',
    'audit_driver_lastName', 'audit_driver_cell', 'audit_driver_carrierName', 'audit_carrier_id',
    'audit_carrier_name', 'audit_carrierName', 'audit_scheduledCarrierName', 'audit_door_id',
    'audit_door_name', 'audit_dock_name', 'audit_warehouse_name', 'audit_spot_id', 'audit_spot_name',
    'audit_stagingLane', 'audit_stageActionName', 'audit_stageActionComment', 'audit_sameDayAppt',
]

FIELDNAMES = LOAD_FIELDS + AUDIT_FIELDS


def main():
    loads = getJuneCheckedInLoads(tenantId, headers)
    logging.info(f'Found {len(loads)} loads checked in during June')

    rows = []
    for load in loads:
        loadId = load.get('id')
        loadNumber = load.get('number')
        loadSiteId = (load.get('site') or {}).get('id')  # audit endpoint requires the load's own site
        loadRow = flattenLoad(load)

        if loadSiteId is None:
            logging.warning(f'Load {loadNumber} ({loadId}) has no site.id; skipping audit fetch')
            audits = []
        else:
            audits = getLoadAudit(tenantId, loadSiteId, loadId, headers)
        logging.info(f'Load {loadNumber} ({loadId}) site {loadSiteId}: {len(audits)} audit entries')

        if audits:
            for entry in audits:
                row = dict(loadRow)          # repeat load info on every audit row
                row.update(flattenAudit(entry))
                rows.append(row)
        else:
            # No audit history: still emit one row so the load isn't silently dropped.
            rows.append(dict(loadRow))

    with open('load_audit_report.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    loadsWritten = len({r['load_id'] for r in rows})
    logging.info(f'Wrote {len(rows)} rows covering {loadsWritten} loads (fetched {len(loads)}) '
                 f'to load_audit_report.csv')


if __name__ == '__main__':
    main()