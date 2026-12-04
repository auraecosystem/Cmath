if(NOT DEFINED RUNNER OR NOT DEFINED WORK_DIR)
    message(FATAL_ERROR "RUNNER and WORK_DIR are required")
endif()

file(MAKE_DIRECTORY "${WORK_DIR}/parser-regression")

function(run_parser_case name contents expected_error)
    set(input_file "${WORK_DIR}/parser-regression/${name}.mth")
    file(WRITE "${input_file}" "${contents}")
    execute_process(
        COMMAND "${RUNNER}" "${input_file}"
        RESULT_VARIABLE result
        OUTPUT_VARIABLE output
        ERROR_VARIABLE error
    )

    if(expected_error)
        if(result EQUAL 0 OR NOT error MATCHES "numeric token overflows binary64")
            message(FATAL_ERROR
                "${name}: expected decimal-overflow rejection; result=${result}; stderr=${error}")
        endif()
    else()
        if(error MATCHES "Parse error" OR NOT error MATCHES "Corpus record count mismatch")
            message(FATAL_ERROR
                "${name}: expected token to parse before the one-record corpus-count check; stderr=${error}; stdout=${output}")
        endif()
    endif()
endfunction()

run_parser_case(
    decimal_overflow
    "overflow exp 1e309 0 -> inf 0\n"
    TRUE
)
run_parser_case(
    representable_subnormal
    "subnormal exp 4.9406564584124654e-324 0 -> 1 0\n"
    FALSE
)
run_parser_case(
    explicit_infinity
    "infinity exp inf 0 -> inf 0\n"
    FALSE
)
