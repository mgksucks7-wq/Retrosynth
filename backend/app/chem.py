"""RDKit-backed structure validation. Never silently changes a structure."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional

from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem import inchi as rdinchi

RDLogger.DisableLog("rdApp.*")  # we surface errors ourselves


@dataclass
class MoleculeRecord:
    valid: bool
    input: str
    error: Optional[str] = None
    canonical_smiles: Optional[str] = None  # canonical form of the input exactly as parsed
    normalized_smiles: Optional[str] = None  # after standardization (may differ)
    formula: Optional[str] = None
    mol_weight: Optional[float] = None
    inchi: Optional[str] = None
    inchikey: Optional[str] = None
    normalization_changes: list[str] = field(default_factory=list)
    svg: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


MAX_INPUT_LEN = 5000


def _svg(mol) -> str:
    from rdkit.Chem.Draw import rdMolDraw2D

    d = rdMolDraw2D.MolDraw2DSVG(320, 240)
    rdMolDraw2D.PrepareAndDrawMolecule(d, mol)
    d.FinishDrawing()
    return d.GetDrawingText()


def _describe(mol, record: MoleculeRecord, with_svg: bool) -> MoleculeRecord:
    record.valid = True
    record.canonical_smiles = Chem.MolToSmiles(mol)
    record.formula = rdMolDescriptors.CalcMolFormula(mol)
    record.mol_weight = round(Descriptors.MolWt(mol), 4)
    try:
        record.inchi = rdinchi.MolToInchi(mol)
        record.inchikey = rdinchi.InchiToInchiKey(record.inchi) if record.inchi else None
    except Exception as exc:  # pragma: no cover - rdkit-internal failures
        record.normalization_changes.append(f"InChI generation failed: {exc}")
    if with_svg:
        try:
            record.svg = _svg(mol)
        except Exception:  # pragma: no cover
            record.svg = None
    # Show (not apply) what standardization would change.
    try:
        std = rdMolStandardize.Cleanup(Chem.Mol(mol))
        largest = rdMolStandardize.LargestFragmentChooser().choose(std)
        record.normalized_smiles = Chem.MolToSmiles(std)
        if Chem.MolToSmiles(std) != record.canonical_smiles:
            record.normalization_changes.append(
                f"Standardization would change SMILES to {Chem.MolToSmiles(std)}"
            )
        if Chem.MolToSmiles(largest) != Chem.MolToSmiles(std):
            record.normalization_changes.append(
                "Input has multiple fragments (salt/mixture); the largest fragment is "
                f"{Chem.MolToSmiles(largest)}. Screening uses the full input and each fragment."
            )
    except Exception as exc:  # pragma: no cover
        record.normalization_changes.append(f"Standardization check failed: {exc}")
    return record


def validate_smiles(smiles: str, with_svg: bool = False) -> MoleculeRecord:
    rec = MoleculeRecord(valid=False, input=smiles)
    if not isinstance(smiles, str) or not smiles.strip():
        rec.error = "Empty SMILES"
        return rec
    smiles = smiles.strip()
    rec.input = smiles
    if len(smiles) > MAX_INPUT_LEN:
        rec.error = f"SMILES longer than {MAX_INPUT_LEN} characters"
        return rec
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        rec.error = "RDKit could not parse this SMILES (malformed or chemically invalid)"
        return rec
    return _describe(mol, rec, with_svg)


def validate_molblock(block: str, with_svg: bool = False) -> MoleculeRecord:
    rec = MoleculeRecord(valid=False, input=block[:200])
    if len(block) > 5_000_000:
        rec.error = "Molfile too large"
        return rec
    mol = Chem.MolFromMolBlock(block)
    if mol is None:
        rec.error = "RDKit could not parse this MOL block"
        return rec
    return _describe(mol, rec, with_svg)


def parse_sdf_text(text: str, with_svg: bool = False, limit: int = 1000) -> list[MoleculeRecord]:
    out: list[MoleculeRecord] = []
    supplier = Chem.SDMolSupplier()
    supplier.SetData(text)
    for i, mol in enumerate(supplier):
        if i >= limit:
            break
        rec = MoleculeRecord(valid=False, input=f"SDF record {i + 1}")
        if mol is None:
            rec.error = "Could not parse record"
        else:
            _describe(mol, rec, with_svg)
        out.append(rec)
    return out


def fragments(smiles: str) -> list[MoleculeRecord]:
    """Individual components of a multi-fragment SMILES (for screening salts/mixtures)."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return []
    frags = Chem.GetMolFrags(mol, asMols=True)
    if len(frags) <= 1:
        return []
    return [_describe(f, MoleculeRecord(valid=False, input=Chem.MolToSmiles(f)), False) for f in frags]
