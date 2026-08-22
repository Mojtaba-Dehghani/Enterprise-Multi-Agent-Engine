function useCustomThemeProvider() {
  const commonTheme = {
    palette: {
      common: {
        main: "#1677ff",
        red: "#EA5455",
        text_gray: "#AEAEAE",
      },
    },
  };

  const themeDark = {
    palette: {
      mode: "dark",
      ...commonTheme.palette,
      primary: {
        main: "#1677ff",
        bg_body_light: "#191C2B",
        bg_body: "#111423",
        border: "#4f5a83",
        text: "#fff",
        text_light: "#fff",
      },
      error: {
        main: "#EA5455",
      },
      secondary: {
        main: "#111423",
      },
    },
    typography: {
      fontFamily: ["IRANSansX", "Courier New", "Courier", "monospace"].join(
        ",",
      ),
    },
    components: {
      MuiTypography: {
        styleOverrides: {
          root: {
            "&.MuiTypography-root": {
              color: " white", // Set your desired value text color here
            },
          },
        },
      },

      MuiInput: {
        styleOverrides: {
          root: {
            "& .MuiInput-input.Mui-disabled": {
              color: "white", // Set your desired value text color here
              "-webkit-text-fill-color": "unset",
              opacity: "0.6",
            },
          },
        },
      },
      MuiTextField: {
        styleOverrides: {
          root: {
            "& .MuiInputLabel-root": {
              color: "#fff !important", // Set your desired label color here
            },
            "& .MuiInputBase-input": {
              color: "#fff", // Set your desired font color here
            },
            "& .MuiOutlinedInput-root": {
              "& fieldset": {
                borderColor: "#4f5a83", // Set your desired border color here
              },
              "&:hover fieldset": {
                borderColor: "#4f5a83", // Set your desired hover border color here
              },
              // Customize the focused state
              "&.Mui-focused fieldset": {
                borderColor: "#4f5a83", // Set your desired focused border color here
              },
            },
          },
        },
      },
      MuiFormHelperText: {
        styleOverrides: {
          root: {
            color: "#fff", // Set your desired helperText color here
          },
        },
      },
      MuiFormControlLabel: {
        styleOverrides: {
          label: {
            color: "#fff", // Customize the label color
            fontSize: "16px", // Customize the label font size
            fontWeight: 700, // Customize the label font weight
            "&.Mui-disabled": {
              color: "#4E4E4E", // Checkbox color when disabled
            },
          },
        },
      },
      MuiCheckbox: {
        styleOverrides: {
          root: {
            color: "#fff", // Customize the checkbox color when unchecked
            "&.MuiCheckbox-root.Mui-checked": {
              color: "#fff", // Customize the checkbox color when checked
            },
            "&.Mui-disabled": {
              color: "#4E4E4E !important", // Checkbox color when disabled
            },
          },
        },
      },
      MuiSwitch: {
        styleOverrides: {
          root: {
            color: "#fff", // Customize the switch color when unchecked
            "& .MuiSwitch-switchBase.Mui-checked": {
              color: "#7367AA", // Customize the switch color when checked
            },
            "& .MuiSwitch-switchBase+.MuiSwitch-track": {
              backgroundColor: "#fff",
            },
            "&.Mui-disabled": {
              color: "#4E4E4E !important", // switch color when disabled
            },
          },
        },
      },
      MuiAutocomplete: {
        styleOverrides: {
          root: {
            "& .MuiInputBase-root.Mui-disabled": {
              // Customize the disabled state of the input
              color: "gray", // Disabled input color
              backgroundColor: "#212535", // Disabled input background color
            },
            "& .MuiAutocomplete-clearIndicator, .MuiAutocomplete-popupIndicator":
              {
                // Customize the clear and popup indicators
                color: "#fff", // Indicator color
              },
            "& .MuiAutocomplete-paper": {
              backgroundColor: "#212535", // Disabled input background color
            },
          },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: {
            color: "white",
            backgroundColor: "#2C3146",
            "& .MuiChip-deleteIcon": {
              color: "white",
            },
          },
        },
      },
      MuiPaper: {
        styleOverrides: {
          root: {
            "&.MuiAutocomplete-paper": {
              backgroundColor: "#191C2B",
            },
            "& .MuiAutocomplete-option": {
              color: "white",
            },
            "& .MuiAutocomplete-option.Mui-focused,.MuiAutocomplete-option[aria-selected='true'],.MuiAutocomplete-option[aria-selected='true'].Mui-focused":
              {
                backgroundColor: "#111423 !important",
              },
          },
        },
      },
      MuiButton: {
        styleOverrides: {
          root: {
            color: "#fff",
            "&.Mui-disabled": {
              color: "#4E4E4E", // Checkbox color when disabled
            },
          },
        },
      },
    },
  };

  const themeLight = {
    palette: {
      mode: "light",
      ...commonTheme.palette,
      primary: {
        main: "#1677ff",
        bg_body_light: "#F8F8F8",
        bg_body: "#fff",
        border: "#988EC5",
        text: "#333333",
        text_light: "#666666",
      },
      error: {
        main: "#EA5455",
      },
      secondary: {
        main: "#fff",
      },
    },
    typography: {
      fontFamily: ["IRANSansX", "Courier New", "Courier", "monospace"].join(
        ",",
      ),
    },
  };
  return { themeDark, themeLight };
}

export default useCustomThemeProvider;
