sknano_add_analysis_module(
    NAME siunkim
    HEADERS include/siunkim/DY.h include/siunkim/fake.h include/siunkim/closnff.h
    SOURCES src/DY.cc src/fake.cc src/closnff.cc
    LINKDEF include/siunkim/LinkDef.hpp
    ANALYZERS DY fake closnff)
