import httpx
import structlog
from langchain_core.tools import tool

logger = structlog.get_logger()

RXNAV_BASE_URL = "https://rxnav.nlm.nih.gov/REST"


@tool
async def resolve_drug_identifiers(drug_names: list[str]) -> dict:
    """Resolve medication names to RxNorm identifiers and get drug class info.

    Uses the NIH RxNav API to validate drug names and retrieve their
    RxCUI identifiers, synonyms, and therapeutic classes.

    Args:
        drug_names: List of medication names to resolve.

    Returns:
        Dictionary with resolved drug information for each medication.
    """
    resolved = []

    async with httpx.AsyncClient(timeout=30) as client:
        for drug in drug_names:
            drug_info = {"input_name": drug, "resolved": False}
            try:
                # Resolve to RxCUI
                resp = await client.get(
                    f"{RXNAV_BASE_URL}/rxcui.json",
                    params={"name": drug, "search": 1},
                )
                data = resp.json()
                rxcui_list = data.get("idGroup", {}).get("rxnormId", [])

                if not rxcui_list:
                    # Try approximate match
                    resp = await client.get(
                        f"{RXNAV_BASE_URL}/approximateTerm.json",
                        params={"term": drug, "maxEntries": 1},
                    )
                    approx = resp.json()
                    candidates = approx.get("approximateGroup", {}).get("candidate", [])
                    if candidates:
                        rxcui_list = [candidates[0].get("rxcui")]

                if not rxcui_list:
                    resolved.append(drug_info)
                    continue

                rxcui = rxcui_list[0]
                drug_info["rxcui"] = rxcui
                drug_info["resolved"] = True

                # Get properties
                resp = await client.get(f"{RXNAV_BASE_URL}/rxcui/{rxcui}/properties.json")
                if resp.status_code == 200:
                    props = resp.json().get("properties", {})
                    drug_info["normalized_name"] = props.get("name", drug)
                    drug_info["synonym"] = props.get("synonym", "")
                    drug_info["tty"] = props.get("tty", "")  # Term type

                # Get drug classes via RxClass
                try:
                    resp = await client.get(
                        f"{RXNAV_BASE_URL}/rxclass/class/byDrugName.json",
                        params={"drugName": drug, "relaSource": "ATC"},
                    )
                    if resp.status_code == 200:
                        classes_data = resp.json()
                        drug_classes = []
                        for group in classes_data.get("rxclassDrugInfoList", {}).get(
                            "rxclassDrugInfo", []
                        ):
                            class_info = group.get("rxclassMinConceptItem", {})
                            drug_classes.append(class_info.get("className", ""))
                        drug_info["therapeutic_classes"] = drug_classes[:5]
                except Exception:
                    pass

            except Exception as e:
                logger.error("RxNav lookup failed", drug=drug, error=str(e))
                drug_info["error"] = str(e)

            resolved.append(drug_info)

    # Identify potential duplicate therapies (same therapeutic class)
    class_to_drugs: dict[str, list[str]] = {}
    for d in resolved:
        for cls in d.get("therapeutic_classes", []):
            class_to_drugs.setdefault(cls, []).append(d["input_name"])
    duplicates = {cls: drugs for cls, drugs in class_to_drugs.items() if len(drugs) > 1}

    return {
        "drugs": resolved,
        "total_resolved": sum(1 for d in resolved if d["resolved"]),
        "total_unresolved": sum(1 for d in resolved if not d["resolved"]),
        "potential_duplicate_classes": duplicates,
    }


@tool
async def get_drug_info(drug_name: str) -> dict:
    """Get detailed information about a single medication from RxNav.

    Args:
        drug_name: The name of the medication to look up.

    Returns:
        Dictionary with drug details including class, properties, etc.
    """
    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get(
                f"{RXNAV_BASE_URL}/rxcui.json",
                params={"name": drug_name, "search": 1},
            )
            data = resp.json()
            rxcui_list = data.get("idGroup", {}).get("rxnormId", [])

            if not rxcui_list:
                return {"error": f"Drug '{drug_name}' not found in RxNorm"}

            rxcui = rxcui_list[0]

            resp = await client.get(f"{RXNAV_BASE_URL}/rxcui/{rxcui}/properties.json")
            props = resp.json().get("properties", {})

            return {
                "name": props.get("name", drug_name),
                "rxcui": rxcui,
                "synonym": props.get("synonym", ""),
            }
        except Exception as e:
            logger.error("Drug info lookup failed", drug=drug_name, error=str(e))
            return {"error": str(e)}
