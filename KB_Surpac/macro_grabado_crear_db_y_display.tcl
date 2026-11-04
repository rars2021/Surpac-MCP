######################################################################
#
# Macro Name    : C:/Dev-Rars/softmin/surpac-mcp/_salidas/exp1/grabado1.tcl
#
# Version       : Surpac 7.9 (x64)
#
# Creation Date : Tue Oct 13 17:57:09 2026
#
# Description   : 
#
######################################################################

set status [ SclFunction "DHL DATABASE DEFINITION" {
  frm10010={
    {
      dbname="lpdemo"
    }
  }
  frm10011={
    {
      _action="apply"
    }
  }
  frm10020={
    {
      dbtyp="access"
      xyzcal="CALCULATED"
    }
  }
  frm10021={
    {
      scroll_1={
        {
          table_name="assay"
          table_type="interval"
          time_dependent="N"
        }
      }
    }
  }
  frmcreateDatabase={
    {
      mand_fields1=table { mand_nulls_for_table1 mand_index_for_table1 mand_length_for_table1 mand_decimals_for_table1 mand_lo_bound_for_table1 mand_hi_bound_for_table1 } {
        { null null "20" null null null }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "0" "9999" }
        { "Y" null "8" null null null }
      }
      opt_fields1={
        {
          opt_field_for_table1="hole_type"
          opt_type_for_table1="character"
          opt_nulls_for_table1="Y"
          opt_length_for_table1="10"
          opt_decimals_for_table1=null
          opt_case_for_table1="mixed"
          opt_lo_bound_for_table1=null
          opt_hi_bound_for_table1=null
          valid_entries_for_table1=""
          phys_or_virt_for_table1="physical"
          reference_field_for_table1=null
        }
      }
      mand_fields2=table { mand_nulls_for_table2 mand_index_for_table2 mand_length_for_table2 mand_decimals_for_table2 mand_lo_bound_for_table2 mand_hi_bound_for_table2 } {
        { null null "20" null null null }
        { null null "7" "2" "0" "9999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "6" "2" "-90" "90" }
        { "N" null "6" "2" "0" "360" }
      }
      opt_fields2={
        {
          opt_field_for_table2=""
          opt_type_for_table2="character"
          opt_nulls_for_table2="Y"
          opt_length_for_table2="10"
          opt_decimals_for_table2=null
          opt_case_for_table2="mixed"
          opt_lo_bound_for_table2=null
          opt_hi_bound_for_table2=null
          valid_entries_for_table2=""
          phys_or_virt_for_table2="physical"
          reference_field_for_table2=null
        }
      }
      mand_fields3=table { mand_nulls_for_table3 mand_index_for_table3 mand_length_for_table3 mand_decimals_for_table3 mand_lo_bound_for_table3 mand_hi_bound_for_table3 } {
        { null null "50" null null null }
        { null null "50" null null null }
        { null null "6" null null null }
        { "N" null "8" "2" "-999999" "9999999" }
        { "Y" null "32" null null null }
      }
      opt_fields3={
        {
          opt_field_for_table3=""
          opt_type_for_table3="character"
          opt_nulls_for_table3="Y"
          opt_length_for_table3="10"
          opt_decimals_for_table3=null
          opt_case_for_table3="mixed"
          opt_lo_bound_for_table3=null
          opt_hi_bound_for_table3=null
          valid_entries_for_table3=""
          phys_or_virt_for_table3="physical"
          reference_field_for_table3=null
        }
      }
      mand_fields4=table { mand_nulls_for_table4 mand_index_for_table4 mand_length_for_table4 mand_decimals_for_table4 mand_lo_bound_for_table4 mand_hi_bound_for_table4 } {
        { "N" null "50" null null null }
        { "N" null "50" null null null }
        { "N" null "1" null null null }
        { "Y" null "20" null null null }
        { "Y" null "23" null null null }
        { "Y" null "23" null null null }
        { "N" null "32" null null null }
        { "N" null "32" null null null }
        { "N" null "5" null null null }
        { "N" null "16" null null null }
        { "N" null "32" null null null }
        { "N" null "32" null null null }
        { "N" null "4" null "1" "9" }
        { "N" null "16" null null null }
        { "N" null "4" "2" "0.01" "9" }
      }
      opt_fields4={
        {
          opt_field_for_table4=""
          opt_type_for_table4="character"
          opt_nulls_for_table4="Y"
          opt_length_for_table4="10"
          opt_decimals_for_table4=null
          opt_case_for_table4="mixed"
          opt_lo_bound_for_table4=null
          opt_hi_bound_for_table4=null
          valid_entries_for_table4=""
          phys_or_virt_for_table4="physical"
          reference_field_for_table4=null
        }
      }
      mand_fields5=table { mand_nulls_for_table5 mand_index_for_table5 mand_length_for_table5 mand_decimals_for_table5 mand_lo_bound_for_table5 mand_hi_bound_for_table5 } {
        { null null "20" null null null }
        { "Y" "none" "10" null null null }
        { null null "7" "2" "0" "9999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { null null "7" "2" "0" "9999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
        { "N" null "11" "3" "-999999" "9999999" }
      }
      opt_fields5={
        {
          opt_field_for_table5="au"
          opt_type_for_table5="real"
          opt_nulls_for_table5="Y"
          opt_length_for_table5="10"
          opt_decimals_for_table5="2"
          opt_case_for_table5=null
          opt_lo_bound_for_table5="0"
          opt_hi_bound_for_table5="999"
          valid_entries_for_table5=null
          phys_or_virt_for_table5="physical"
          reference_field_for_table5=null
        }
      }
    }
  }
}]

set status [ SclFunction "DHL DATABASE DEFINITION" {} ]

set status [ SclFunction "DISPLAY DRILLHOLES DOCKABLE" {} ]

set status [ SclFunction "GET DATABASE HANDLE" {
  sessionType="GeologyDatabase"
  DatabaseHandle="GEOLOGY"
  DatabaseType="drillholes"
  DatabaseName="lpdemo"
  DatabaseEditable=true
  result=1
}]

set status [ SclFunction "DRILLHOLE ATTRIBUTES" {
  trace_colour="forest green"
  trace_thickness="1"
  table="assay"
  field="au"
  tick_mark_weight="1"
  rescale="true"
  text_performance="true"
  cylinder_style="no cylinders"
  cylinder_radius="1"
  cylinder_maximum="50"
  show_collars="true"
}]

set status [ SclFunction "DRILLHOLE COLLARS" {
  show_collars="true"
  collar_marker="(+)"
  collar_marker_size="0.5"
  position="along path"
  collar_offset="0"
  fld={
    "hole_id"
  }
  decimals={
    "-1"
  }
  font_style={
    "Default"
  }
  font_size={
    "1.0"
  }
  font_units={
    "oru"
  }
  label_position={
    "collar"
  }
  num_rows="1"
}]

set status [ SclFunction "DRILLHOLE GEOLOGY" {
  num_rows="0"
}]

set status [ SclFunction "DRILLHOLE LABELS" {
  tick_length="1"
  tbl={
    "assay"
  }
  fld={
    "au"
  }
  position={
    "right"
  }
  offset={
    "1.0"
  }
  decimals={
    "2"
  }
  use_styles={
    "true"
  }
  colour={
    ""
  }
  font_style={
    "Default"
  }
  font_size={
    "1.0"
  }
  font_units={
    "oru"
  }
  alignment={
    "left"
  }
  combine={
    "true"
  }
  minValue={
    ""
  }
  maxValue={
    ""
  }
  selectable={
    "true"
  }
  num_rows="1"
}]

set status [ SclFunction "DRILLHOLE GRAPHS" {
  num_rows="0"
}]

set status [ SclFunction "DRILLHOLE DEPTH MARKERS" {
  position="left"
  offset="5"
  decimals="2"
  use_styles="false"
  colour=""
  font_style="Default"
  font_size="1"
  font_units="oru"
  alignment="right"
  major="10"
  minor="0"
  display="false"
  major_length="3"
  minor_length="1"
}]

set status [ SclFunction "DRILLHOLE APPARENT DIP MARKERS" {
  num_rows="0"
}]

set status [ SclFunction "DRILLHOLE DOCKABLE CLOSE" {} ]

