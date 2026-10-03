import React from 'react';
import Select from 'react-select';

const CustomSelect = ({ styles, ...props }) => {
  const customStyles = {
    control: (base, state) => ({
      ...base,
      borderColor: state.isFocused ? '#7A3691' : '#E5E7EB',
      boxShadow: state.isFocused ? '0 0 0 1px #7A3691' : 'none',
      '&:hover': {
        borderColor: state.isFocused ? '#7A3691' : '#D1D5DB'
      },
      borderRadius: '0.375rem',
      minHeight: '38px',
      ...styles?.control?.(base, state)
    }),
    option: (base, state) => ({
      ...base,
      backgroundColor: state.isSelected ? '#7A3691' : state.isFocused ? '#f3e8f5' : 'white',
      color: state.isSelected ? 'white' : '#374151',
      cursor: 'pointer',
      ...styles?.option?.(base, state)
    }),
    singleValue: (base, state) => ({
      ...base,
      display: state.selectProps.menuIsOpen ? 'none' : 'block',
      ...styles?.singleValue?.(base, state)
    }),
    ...styles
  };

  return (
    <Select
      classNamePrefix="react-select"
      styles={customStyles}
      {...props}
    />
  );
};

export default CustomSelect;
