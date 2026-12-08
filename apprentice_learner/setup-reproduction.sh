#!/usr/bin/env bash
# Install in a new, dedicated scratch directory outside the repository.
set -euo pipefail

root="$(realpath -m "${1:?provide a new scratch directory}")"
mkdir "$root"
clone() {
    git clone --no-checkout "$1" "$root/$2"
    git -C "$root/$2" checkout --detach "$3"
}

clone https://github.com/apprenticelearner/AL_Core.git AL_Core 2fab6e57835b6eb3dfa8ced7b0e60379466bb90c
clone https://github.com/apprenticelearner/AL_Train.git AL_Train 63e9a4d1a7c3b5a6add3c690b58117be7549832e
clone https://github.com/DannyWeitekamp/numbert.git numbert 40b5e5d11a264b1daa5bf9b4954b7320c2f3785b
clone https://github.com/DannyWeitekamp/STAND.git STAND e5c990fba9becc38a8043f2a7b86fafb6c7fcbaf
clone https://github.com/IdentityOS/IdentityOS.git IdentityOS 91ae328e69b3edf14491ac85c8e3b27ed5fd661f

uv venv --python 3.11.18 "$root/venv"
python="$root/venv/bin/python"
sed -i 's/inspect\.getargspec(/inspect.getfullargspec(/g' "$root/numbert/numbert/operator.py"
sed -i '/^        self.register_transform("object", "nb_object", numbalizer.state_to_nb_objects)$/c\        if numbalizer is not None:\n            self.register_transform("object", "nb_object", numbalizer.state_to_nb_objects)' \
    "$root/AL_Core/apprentice/working_memory/representation/representation.py"
uv pip install --python "$python" --index-url https://download.pytorch.org/whl/cpu 'torch==2.15.0+cpu'
uv pip install --python "$python" \
    'numpy==1.26.4' 'scipy==1.17.1' 'scikit-learn==1.9.1' 'numba==0.58.1' \
    'cre==0.5.1' 'concept-formation==0.3.4' 'py-search==2.0.1' \
    'pytest==9.2.0' pytest-benchmark flask setuptools \
    'colorama==0.4.3' coloredlogs 'munkres==1.0.12' 'ordered-set==3.0.2' \
    'prettytable==0.7.2' 'pytz==2018.5' 'six==1.11.0' 'tabulate==0.8.2' \
    'verlib==0.1' jsondiff nltk PyYAML multiprocess dill \
    -e "$root/IdentityOS"
uv pip install --python "$python" --no-deps \
    -e "$root/numbert" -e "$root/STAND" -e "$root/AL_Core"

"$python" -c 'from apprentice.agents.ModularAgent import ModularAgent; from identityos import Identity'
