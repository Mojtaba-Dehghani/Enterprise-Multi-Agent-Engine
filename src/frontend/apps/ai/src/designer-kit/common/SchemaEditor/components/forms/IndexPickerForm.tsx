import { useEffect, useMemo, useState } from "react";
import {
  Control,
  Controller,
  FieldErrors,
  UseFormRegister,
  UseFormReturn,
  UseFormSetValue,
  UseFormWatch,
} from "react-hook-form";
import {
  KdpaAutoComplete,
  KdpaBadge,
  KdpaInput,
  KdpaInputProps,
} from "kdpa-components";
import { Popup } from "designer-kit/common";
import { usePropsContext } from "../../contexts/PropsProvider";
import {
  ArrayItemIndexData,
  ArrayItemType,
  IndexFormData,
} from "./ArrayItemIndexForm";
import { DynamicIndexType, SelectedIndexType } from "../../types/type";
import { isDynamicIndex } from "./GeneratedSelectedPath";
import { useTranslation } from "react-i18next";

interface IndexPickerFormProps {
  watch: UseFormWatch<IndexFormData>;
  control: Control<IndexFormData>;
  register: UseFormRegister<IndexFormData>;
  setValue: UseFormSetValue<IndexFormData>;
  item?: IndexFormData;
  formState: { errors: FieldErrors<IndexFormData> };
}

interface IndexPickerProps {
  handleCreate: (formData: IndexFormData, formRegistryName: string) => void;
  formstate: UseFormReturn<any>;
  inputProps?: KdpaInputProps;
  field: IndexFormData["field"];
  formRegistryName: string;
  item?: IndexFormData;
}

function ValidationBadge({ message }: { message?: string }) {
  if (!message) return null;
  return (
    <div className="text-right mt-1">
      <KdpaBadge color="danger" className="text-xs">
        {message}
      </KdpaBadge>
    </div>
  );
}

function IndexPickerForm({
  watch,
  control,
  setValue,
  register,
  formState: { errors },
  item,
}: IndexPickerFormProps) {
  const { dynamicIndexes } = usePropsContext();
  const { t } = useTranslation();

  const typeOptions: ArrayItemType[] = [
    {
      label: t("sidebars.left.main_info.STATIC", { defaultValue: "ثابت" }),
      type: "STATIC",
    },
    {
      label: t("common.dynamic", { defaultValue: "پویا" }),
      type: "DYNAMIC",
    },
  ];

  const hasDynamicIndexes = (dynamicIndexes as DynamicIndexType[])?.length > 0;

  // Default type based on provided item
  const defaultType = useMemo(() => {
    if (!item?.type) return undefined;
    return (
      typeOptions.find((opt) => opt.type === (item.type as any)) ??
      (!hasDynamicIndexes ? typeOptions[0] : null)
    );
  }, [item?.type]) as ArrayItemType | undefined;

  // Watch for changes in selected type
  const selectedType = watch("type");
  const isDynamic = selectedType?.type === "DYNAMIC";
  const isStatic = !hasDynamicIndexes || selectedType?.type === "STATIC";

  // Sync initial type
  useEffect(() => {
    if (item?.type && defaultType) setValue("type", defaultType);
  }, [item?.type, defaultType, setValue]);

  return (
    <div className="flex flex-col gap-4 w-56">
      {/* Type Selector */}
      {hasDynamicIndexes && (
        <div>
          <Controller
            name="type"
            control={control}
            defaultValue={defaultType}
            render={({ field: { onChange, value, ...field } }) => (
              <KdpaAutoComplete
                dir="rtl"
                {...field}
                value={value ?? null}
                size="small"
                options={typeOptions}
                getOptionLabel={(opt: any) => opt?.label ?? ""}
                isOptionEqualToValue={(opt, val) => opt.type === val.type}
                onChange={(_, data) => onChange(data)}
                renderOption={(props, option) => (
                  <li {...props} dir="rtl">
                    {option.label}
                  </li>
                )}
                renderInput={(params) => (
                  <KdpaInput
                    {...params}
                    variant="outlined"
                    size="small"
                    error={!!errors?.type}
                    label="نوع"
                    disabled={!hasDynamicIndexes}
                  />
                )}
                noOptionsText={<div dir="rtl">مقداری وجود ندارد</div>}
              />
            )}
          />
          <ValidationBadge message={errors?.type?.message as string} />
        </div>
      )}

      {/* Dynamic Type Selector */}
      {isDynamic && (
        <div>
          <Controller
            name="element"
            control={control}
            defaultValue={item?.element}
            render={({ field: { onChange, value, ...field } }) => (
              <KdpaAutoComplete
                {...field}
                value={value ?? null}
                size="small"
                options={dynamicIndexes as DynamicIndexType[]}
                getOptionLabel={(opt: any) => opt?.name ?? ""}
                isOptionEqualToValue={(opt, val) => opt.guid === val.guid}
                onChange={(_, data) => onChange(data)}
                renderInput={(params) => (
                  <KdpaInput
                    {...params}
                    variant="outlined"
                    size="small"
                    error={!!errors?.element}
                    label="انتخاب"
                  />
                )}
                noOptionsText={<div dir="rtl">مقداری وجود ندارد</div>}
              />
            )}
          />
          <ValidationBadge
            message={errors?.element?.message as unknown as string}
          />
        </div>
      )}

      {/* Static Type → Index Number */}
      {isStatic && (
        <div>
          <KdpaInput
            type="number"
            variant="outlined"
            defaultValue={item?.arrayIndex}
            {...register("arrayIndex", {
              shouldUnregister: true,
              valueAsNumber: true,
            })}
            label="Index"
          />
          <ValidationBadge message={errors?.arrayIndex?.message as string} />
        </div>
      )}
    </div>
  );
}

export default function IndexPicker({
  handleCreate,
  field,
  formstate,
  inputProps,
  formRegistryName,
  item,
}: IndexPickerProps) {
  const [isOpen, setIsOpen] = useState(false);
  const { formState, register, setValue, watch } = formstate;

  const hasError = !!formState.errors?.[formRegistryName];
  const errorMessage = formState.errors?.[formRegistryName]?.message as
    | string
    | undefined;

  const isDefaultIndex =
    field.selectedIndex !== -1 && field.selectedIndex !== undefined;

  const selectedIndexData = (field?.selectedIndex as SelectedIndexType)?.data;
  const isDynamicSelectedIndex = isDynamicIndex(selectedIndexData);

  const defaultItem: ArrayItemIndexData = {
    type: selectedIndexData?.type ?? "STATIC",
    arrayIndex: !isDynamicSelectedIndex
      ? selectedIndexData?.arrayIndex
      : undefined,
    element: isDynamicSelectedIndex ? selectedIndexData?.element : undefined,
  };

  useEffect(() => {
    if (isDefaultIndex) {
      const value = defaultItem.arrayIndex ?? defaultItem.element?.name;
      setValue(formRegistryName, value);
    }
  }, [defaultItem, isDefaultIndex, formRegistryName, setValue]);

  const handleSubmit = (data: IndexFormData) => {
    setIsOpen(false);
    handleCreate({ ...data, field }, formRegistryName);
  };

  return (
    <Popup
      openPopup={isOpen}
      setOpenPopup={setIsOpen}
      item={isDefaultIndex ? defaultItem : item}
      onCreate={handleSubmit}
      renderForm={(props) => <IndexPickerForm {...props} />}
      placement="left"
      contentClassName="z-[1300]"
    >
      <div className="w-full">
        <KdpaInput
          variant="outlined"
          size="small"
          label="اندیس"
          {...register(formRegistryName, {
            required: ` الزامی است ${inputProps?.label} پر کردن  `,
          })}
          {...(inputProps as any)}
          error={hasError}
          InputLabelProps={{ shrink: Boolean(watch(formRegistryName)) }}
        />
        <ValidationBadge message={errorMessage} />
      </div>
    </Popup>
  );
}
