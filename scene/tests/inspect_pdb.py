"""Print a short summary of downloaded mmCIF entries (chains, entities, assemblies)."""
import gzip, sys
import numpy as np
import biotite.structure as struc
import biotite.structure.io.pdbx as pdbx

for path in sys.argv[1:]:
    with gzip.open(path, "rt") as f:
        cif = pdbx.CIFFile.read(f)
    block = cif.block
    a = pdbx.get_structure(cif, model=1)
    a = a[a.res_name != "HOH"]
    print("=" * 100)
    print(path.split("/")[-1], "atoms", len(a), "H", int((a.element == "H").sum()), "chains", len(np.unique(a.chain_id)),
          "hetero", int(a.hetero.sum()))
    try:
        asm = block["pdbx_struct_assembly"]
        print("  assemblies:", list(zip(asm["id"].as_array(str), asm["details"].as_array(str), asm["oligomeric_count"].as_array(str))))
        gen = block["pdbx_struct_assembly_gen"]
        for i, o, c in zip(gen["assembly_id"].as_array(str), gen["oper_expression"].as_array(str), gen["asym_id_list"].as_array(str)):
            print("   gen", i, o[:60], c[:80])
    except Exception as e:
        print("  no assembly info", e)
    try:
        ent = block["entity"]
        ids = ent["id"].as_array(str); desc = ent["pdbx_description"].as_array(str); typ = ent["type"].as_array(str)
        n = len(ids)
        show = range(n) if n <= 14 else list(range(6)) + list(range(n - 3, n))
        for i in show:
            print("   entity", ids[i], typ[i], desc[i][:70])
        if n > 14:
            print("   ... total entities", n)
    except Exception as e:
        print("  no entity info", e)
    ch, first = np.unique(a.chain_id, return_index=True)
    info = []
    for c in ch[np.argsort(first)][:30]:
        m = a.chain_id == c
        info.append(f"{c}:{int(m.sum())}:{a.res_name[m][0]}")
    print("   chains(first 30):", " ".join(info))
    hets = np.unique(a.res_name[a.hetero])
    print("   het residues:", " ".join(hets[:40]))
