"""Find Poppler installation on system."""
from pathlib import Path

def find_poppler():
    """Search for pdftoppm.exe in common locations."""
    search_roots = [
        Path("C:/Program Files"),
        Path("C:/Program Files (x86)"),
        Path("C:/"),
    ]

    results = []
    for root in search_roots:
        if not root.exists():
            continue
        print(f"Searching in {root}...")

        try:
            for path in root.rglob("pdftoppm.exe"):
                if path.exists():
                    results.append(str(path.parent))
                    print(f"  Found: {path.parent}")
                    if len(results) >= 3:  # Limit to 3 results
                        break
        except PermissionError:
            pass

    if results:
        print(f"\n✓ Found {len(results)} Poppler installation(s):")
        for r in results:
            print(f"  - {r}")
        return results[0]
    else:
        print("\n✗ Poppler not found on C: drive")
        return None

if __name__ == "__main__":
    poppler_path = find_poppler()
    if poppler_path:
        print(f"\nUse this path: {poppler_path}")
