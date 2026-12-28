"""Load pure integration modules under an isolated package, without HA's entry point."""
from importlib.machinery import ModuleSpec
from importlib.util import module_from_spec
from pathlib import Path
import sys

source = Path(__file__).resolve().parents[1] / "custom_components" / "balance_neto_mejorado"
spec = ModuleSpec("balance_test_domain", loader=None, is_package=True)
spec.submodule_search_locations = [str(source)]
package = module_from_spec(spec)
sys.modules.setdefault(spec.name, package)
