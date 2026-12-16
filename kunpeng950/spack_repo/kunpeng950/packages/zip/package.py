# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
"""Shadow of the builtin ``zip`` recipe that applies the Homebrew clang fix.

zip 3.0's ``unix/configure`` re-declares ``memset``/``memcpy``/``memcmp`` in
``zip.h`` (via ``-DZMEM``) when its probes fail; clang 15+ treats the resulting
conflicting prototypes as errors and the build aborts with::

    zip.h:728:8: error: conflicting types for 'memcmp' / 'memcpy'

The builtin recipe only applies ``xcode15.patch`` for ``%apple-clang@15:``;
HPCKit's BiSheng compiler (``llvm@19.1.7``, clang-based) is not matched, so the
patch is extended to any clang compiler here.
"""

from spack_repo.builtin.packages.zip.package import Zip as BuiltinZip

from spack.package import *


class Zip(BuiltinZip):
    """Zip is a compression and file packaging/archive utility."""

    # Adopt patch from Homebrew for newer clang (also covers HPCKit BiSheng).
    patch("xcode15.patch", when="%clang@15:")
