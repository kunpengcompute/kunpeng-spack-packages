module fftw3_kinds
  use, intrinsic :: iso_c_binding
  implicit none
  private
  public :: fftw_iodim, fftw_iodim64, fftwf_iodim, fftwf_iodim64, C_FFTW_R2R_KIND
  integer, parameter :: C_FFTW_R2R_KIND = C_INT32_T
  type, bind(C) :: fftw_iodim
     integer(C_INT) :: n, is, os
  end type fftw_iodim
  type, bind(C) :: fftw_iodim64
     integer(C_INTPTR_T) :: n, is, os
  end type fftw_iodim64
  type, bind(C) :: fftwf_iodim
     integer(C_INT) :: n, is, os
  end type fftwf_iodim
  type, bind(C) :: fftwf_iodim64
     integer(C_INTPTR_T) :: n, is, os
  end type fftwf_iodim64
end module fftw3_kinds
