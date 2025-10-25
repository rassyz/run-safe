import pandas as pd

def calculate_acwr(loads):
    """
    loads: list of daily training loads (float)
    """
    if len(loads) < 28:
        raise ValueError("Data kurang dari 28 hari.")

    acute = sum(loads[-7:]) / 7
    chronic = sum(loads[-28:]) / 28
    acwr = acute / chronic if chronic != 0 else 0

    if acwr < 0.8:
        zone = "Rendah (Hijau)"
    elif acwr <= 1.3:
        zone = "Optimal (Kuning)"
    else:
        zone = "Berisiko (Merah)"
    
    return {"acwr": round(acwr, 2), "zone": zone}
