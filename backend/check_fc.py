import asyncio, httpx, hashlib, json

async def check():
    client = httpx.AsyncClient(verify=False, timeout=15)
    resp = await client.post('https://10.1.17.55:7443/service/session', headers={
        'X-Auth-User': 'hcadmin',
        'X-Auth-Key': hashlib.sha256('Cmb@2026'.encode()).hexdigest()
    })
    token = resp.headers.get('X-Auth-Token', '')
    h = {'X-Auth-Token': token}

    site_resp = await client.get('https://10.1.17.55:7443/service/sites', headers=h)
    site_id = site_resp.json()['sites'][0]['uri'].split('/')[-1]

    # VM details
    vms_resp = await client.get(f'https://10.1.17.55:7443/service/sites/{site_id}/vms', headers=h)
    vms = vms_resp.json().get('vms', [])
    print(f'=== VMs ({len(vms)}) ===')
    for vm in vms[:3]:
        cfg = vm.get('vmConfig', {})
        cpu = cfg.get('vcpu', {})
        mem = cfg.get('memory', {})
        nics = cfg.get('nics', [])
        disks = cfg.get('disks', [])
        print(f'  {vm.get("name")}:')
        print(f'    status={vm.get("status")}')
        print(f'    cpu={cpu.get("quantity", "?")} cores')
        print(f'    memory={mem.get("quantity", "?")} MB')
        print(f'    nics={len(nics)}')
        for nic in nics:
            print(f'      ip={nic.get("ip")} mac={nic.get("mac")} vlan={nic.get("vlanId")}')
        print(f'    disks={len(disks)}')
        for disk in disks:
            print(f'      {disk.get("name")} {disk.get("quantityGB", "?")} GB')

    # Datastore details
    ds_resp = await client.get(f'https://10.1.17.55:7443/service/sites/{site_id}/datastores/ex', headers=h)
    ds = ds_resp.json().get('datastores', [])
    print(f'\n=== Datastores ({len(ds)}) ===')
    for d in ds:
        print(f'  {d.get("name")}:')
        print(f'    capacity={d.get("capacityGB")} GB, used={d.get("usedSizeGB", "?")} GB')
        print(f'    status={d.get("status")}')

    # Cluster details
    cl_resp = await client.get(f'https://10.1.17.55:7443/service/sites/{site_id}/clusters', headers=h)
    clusters = cl_resp.json().get('clusters', [])
    print(f'\n=== Clusters ({len(clusters)}) ===')
    for c in clusters:
        print(f'  {c.get("name")}:')
        print(f'    hosts={len(c.get("hosts", []))}')
        print(f'    status={c.get("status")}')

    # Host details
    hosts_resp = await client.get(f'https://10.1.17.55:7443/service/sites/{site_id}/hosts', headers=h)
    hosts = hosts_resp.json().get('hosts', [])
    print(f'\n=== Hosts ({len(hosts)}) ===')
    for ho in hosts:
        print(f'  {ho.get("name")}:')
        print(f'    ip={ho.get("ip")}')
        print(f'    cpu_cores={ho.get("cpu", {}).get("cores", "?")}')
        print(f'    memory_mb={ho.get("memorySizeMB", "?")}')
        print(f'    status={ho.get("status")}')

    await client.aclose()

asyncio.run(check())
