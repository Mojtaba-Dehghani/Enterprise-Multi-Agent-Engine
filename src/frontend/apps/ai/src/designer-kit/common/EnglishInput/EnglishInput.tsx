import { KdpaBadge, KdpaInput } from "kdpa-components";

// import i18n from "@/configs/i18n";
import { Box, CircularProgress } from "@mui/material";
import { useFormContext } from "react-hook-form";

export interface EnglishNameValidationProps {
  label: string;
  required: boolean;
  inputPattern?: any | null;
  inputMinLength?: any | null;
  abbreviation?: boolean;
}

export interface EnglishInputProps {
  label?: string;
  name?: string;
  required?: boolean;
  inputPattern?: any | null;
  inputMinLength?: any | null;
  abbreviation?: boolean;
  validation?: any;
  helperText?: string;
  loading?: boolean;
  [key: string]: any;
}

const englishNameValidation = ({
  label,
  required,
  inputPattern,
  inputMinLength,
  abbreviation = false,
}: EnglishNameValidationProps) => ({
  required: required
    ? `${label} اجباری است`
    : //`${label} ${i18n.t("validation.is_required")}`
      false,
  pattern: inputPattern || {
    value: /^[a-zA-Z][a-zA-Z0-9_]*$/,
    message: "فقط کاراکتر لاتین، عدد و _ مجاز است",
    // message: i18n.t("validation.english_pattern_message"),
  },
  maxLength: abbreviation
    ? {
        value: 10,
        message: "حداکثر 10 کاراکتر مجاز است",
        // message: i18n.t("validation.abbreviation_name_max"),
      }
    : {
        value: 120,
        message: "حداکثر 120 کاراکتر مجاز است",
        // message: i18n.t("validation.english_name_max"),
      },
  minLength: inputMinLength || {
    value: 3,
    message: "حداقل 3 کاراکتر مجاز است",
    // message: i18n.t("validation.english_name_min"),
  },
});

const EnglishInput = ({
  label = "عنوان سیستمی",
  // label = i18n.t("english_title"),
  name = "englishName",
  required = false,
  inputPattern = null,
  inputMinLength = null,
  abbreviation = false,
  validation = englishNameValidation({
    label,
    required,
    inputPattern,
    inputMinLength,
    abbreviation,
  }),
  helperText = abbreviation
    ? "فقط کاراکتر لاتین مجاز است"
    : "فقط کاراکتر لاتین، عدد و _ مجاز است",
  loading = false,
  ...props
}: EnglishInputProps) => {
  const {
    watch,
    formState: { errors },
    register,
  } = useFormContext();
  return (
    <>
      <KdpaInput
        label={label}
        dir="ltr"
        variant="outlined"
        type="string"
        helperText={!errors[name] && helperText}
        onKeyDown={(e: any) => {
          if (loading) e.preventDefault();
        }}
        InputLabelProps={watch && { shrink: watch(name) }}
        {...register(name, validation)}
        InputProps={{
          startAdornment: loading && (
            <Box sx={{ display: "flex", marginInlineStart: "10px" }}>
              <CircularProgress
                size={"20px"}
                className="dark:text-white text-main"
              />
            </Box>
          ),
        }}
        error={Boolean(errors[name])}
        {...props}
      />
      {errors[name] && (
        <div className="text-right mt-1">
          <KdpaBadge color="danger" className="text-xs">
            {errors[name]?.message as string}
          </KdpaBadge>
        </div>
      )}
    </>
  );
};

export default EnglishInput;
