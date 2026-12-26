"""Read-only V1 boot container/V4 candidate layout audit. Never repacks or writes a boot image."""
from pathlib import Path
import hashlib, json, struct
root=Path('boot-audit-input')
v1=(root/'v1/IronFist-B24-Working-boot.img').read_bytes()
images=list((root/'a2').rglob('Image'))
assert len(images)==1,images
v4=images[0].read_bytes()
def sha(x): return hashlib.sha256(x).hexdigest()
assert len(v1)==134217728 and sha(v1)=='700e8ee25bfde9081673bfe9db43edaff2df7e53ee87b7030c197df08dd4ae63'
assert sha(v4)=='ee32f025ded301498fd23d04fee2048b089376bb8272580d6bc85851ae9ad313'
board=(root/'BoardConfig.mk').read_text()
for decl in ('BOARD_BOOT_HEADER_VERSION := 3','BOARD_KERNEL_IMAGE_NAME := Image','BOARD_KERNEL_PAGESIZE := 4096','BOARD_BOOTIMAGE_PARTITION_SIZE := 134217728','BOARD_AVB_ENABLE := true','BOARD_KERNEL_SEPARATED_DTBO := true'):
    assert decl in board,decl
assert v1[:8]==b'ANDROID!'
kernel_size,ramdisk_size,os_version,header_size=struct.unpack_from('<4I',v1,8)
version=struct.unpack_from('<I',v1,40)[0]
assert version==3 and header_size==1580,(version,header_size)
align=lambda n: (n+4095)//4096*4096
kernel_offset=4096
ramdisk_offset=kernel_offset+align(kernel_size)
payload_end=ramdisk_offset+align(ramdisk_size)
assert kernel_size>64 and ramdisk_size>0 and payload_end<len(v1)
old_kernel=v1[kernel_offset:kernel_offset+kernel_size]
ramdisk=v1[ramdisk_offset:ramdisk_offset+ramdisk_size]
def arm64(data): return len(data)>=64 and data[56:60]==b'ARMd'
assert arm64(old_kernel) and arm64(v4)
assert v1[-64:-60]==b'AVBf','V1 footer missing'
major,minor,original_size,vbmeta_offset,vbmeta_size=struct.unpack_from('>IIQQQ',v1,len(v1)-60)
assert payload_end<=original_size<=vbmeta_offset and vbmeta_size>=256 and vbmeta_offset+vbmeta_size<=len(v1)-64
assert v1[vbmeta_offset:vbmeta_offset+4]==b'AVB0'
candidate_end=4096+align(len(v4))+align(ramdisk_size)
assert candidate_end<=original_size,'candidate payload exceeds original AVB image extent'
def u64(data,offset):return struct.unpack_from('<Q',data,offset)[0]
report={'reference_sha256':sha(v1),'candidate_sha256':sha(v4),'header_version':version,'header_bytes':header_size,
'partition_bytes':len(v1),'reference_kernel_bytes':kernel_size,'candidate_kernel_bytes':len(v4),
'reference_ramdisk_bytes':ramdisk_size,'reference_ramdisk_sha256':sha(ramdisk),
'page_bytes':4096,'reference_payload_end':payload_end,'candidate_layout_end_estimate':candidate_end,
'original_avb_image_bytes':original_size,'avb_footer_version':[major,minor],'avb_vbmeta_offset':vbmeta_offset,
'avb_vbmeta_size':vbmeta_size,'reference_arm64_image_text_offset':u64(old_kernel,8),'candidate_arm64_image_text_offset':u64(v4,8),
'reference_arm64_image_size_field':u64(old_kernel,16),'candidate_arm64_image_size_field':u64(v4,16),
'limitations':['No new boot image was created.','AVB signature is not transferable to a modified image; structure only, not signature verification.','Vendor_boot, dtbo and module ABI/ROM compatibility remain unverified.','No actual device boot or root test.']}
Path('vmax-boot-layout-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
print('PASS: pinned reference and candidate hashes, header v3, ARM64 image and layout capacity; no repack performed.')
