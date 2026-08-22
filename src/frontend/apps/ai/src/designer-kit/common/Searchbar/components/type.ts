import { ReactElement } from "react";

export interface searchOption<T, L> {
    label: string;
    keyValue: string;
    type: SearchOptionNestedType,
    multiSelect?: boolean;
    listOptions?: searchAutoCompleteOption<T, L>[];
}

export interface searchAutoCompleteOption<T, L> {
    label: string;
    dropDownLabel?: T;
    value: L;
}

export interface searchBadgeGroup {
    label: BadgeType<string>;
    operand: BadgeType<IncludeEnum>;
    value: BadgeType<string | unknown>;
}


export interface BadgeType<T> {
    selectedOption: {
        label: string;
        value: T;
    },
    keyValue: string,
    editable?: boolean;
    isEditMode?: boolean;
    valueType?: SearchOptionNestedType,
    listOptions?: searchAutoCompleteOption<string | ReactElement, unknown>[];
}

export enum IncludeEnum {
    INCLUDE = "include",
    EXCLUDE = "exclude",
}

export enum IncludeSymbolEnum {
    INCLUDE = "=",
    EXCLUDE = "!=",
}

export enum SearchOptionNestedType {
    list = "list",
    text = "text"
}