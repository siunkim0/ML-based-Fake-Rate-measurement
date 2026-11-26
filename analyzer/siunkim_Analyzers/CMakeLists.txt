sknano_add_analysis_module(
    NAME siunkim
    HEADERS include/siunkim/DY.h include/siunkim/fake.h
    SOURCES src/DY.cc src/fake.cc
    LINKDEF include/siunkim/LinkDef.hpp
    ANALYZERS DY fake)
