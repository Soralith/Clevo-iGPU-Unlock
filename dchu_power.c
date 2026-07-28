#include <linux/module.h>
#include <linux/acpi.h>

static const guid_t dchu_guid =
	GUID_INIT(0x93f224e4, 0xfbdc, 0x4bbf,
		  0xad, 0xd6, 0xdb, 0x71, 0xbd, 0xc0, 0xaf, 0xad);

static uint mode = 1;
module_param(mode, uint, 0644);
MODULE_PARM_DESC(mode, "Power mode: 0=Quiet, 1=PowerSaving, 2=Performance, 3=Entertainment");

static int __init dchu_power_init(void)
{
	acpi_handle handle;
	u8 buf[4] = { mode, 0, 0, 0x19 };
	union acpi_object argv4[4];
	union acpi_object pkg_elem;
	union acpi_object pkg;
	struct acpi_object_list input;
	struct acpi_buffer output = { ACPI_ALLOCATE_BUFFER, NULL };
	acpi_status status;

	if (ACPI_FAILURE(acpi_get_handle(NULL, "\\_SB.DCHU", &handle))) {
		pr_err("dchu_power: \\_SB.DCHU not found\n");
		return -ENODEV;
	}

	argv4[0].type = ACPI_TYPE_BUFFER;
	argv4[0].buffer.pointer = (u8 *)&dchu_guid;
	argv4[0].buffer.length = 16;

	argv4[1].type = ACPI_TYPE_INTEGER;
	argv4[1].integer.value = 1;

	argv4[2].type = ACPI_TYPE_INTEGER;
	argv4[2].integer.value = 0x79;

	pkg_elem.type = ACPI_TYPE_BUFFER;
	pkg_elem.buffer.pointer = buf;
	pkg_elem.buffer.length = sizeof(buf);

	pkg.type = ACPI_TYPE_PACKAGE;
	pkg.package.count = 1;
	pkg.package.elements = &pkg_elem;

	argv4[3] = pkg;

	input.count = 4;
	input.pointer = argv4;

	status = acpi_evaluate_object(handle, "_DSM", &input, &output);
	if (ACPI_FAILURE(status)) {
		pr_err("dchu_power: _DSM failed: %s\n",
		       acpi_format_exception(status));
		return -EIO;
	}

	if (output.pointer) {
		union acpi_object *obj = output.pointer;
		if (obj->type == ACPI_TYPE_INTEGER)
			pr_info("dchu_power: _DSM returned 0x%llx (mode=%u)\n",
				obj->integer.value, mode);
		else
			pr_info("dchu_power: _DSM returned type=%u (mode=%u)\n",
				obj->type, mode);
		ACPI_FREE(output.pointer);
	}

	pr_info("dchu_power: power mode %u set\n", mode);
	return 0;
}

static void __exit dchu_power_exit(void)
{
	pr_info("dchu_power: unloaded\n");
}

module_init(dchu_power_init);
module_exit(dchu_power_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Sora");
MODULE_DESCRIPTION("Set Clevo/Insyde DCHU power mode (no full CCC driver)");
