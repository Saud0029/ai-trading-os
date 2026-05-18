import logging
import structlog

from app.ops.log_buffer import log_buffer_processor


def configure_logging(debug: bool = False) -> None:
    log_level = logging.DEBUG if debug else logging.INFO

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        log_buffer_processor,
    ]

    if debug:
        processors = shared_processors + [
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.dev.ConsoleRenderer(),
        ]
    else:
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
    )

    # Bridge stdlib logging so third-party libraries (ccxt, sqlalchemy, etc.)
    # are not silently filtered by the default WARNING root logger.
    logging.basicConfig(level=log_level, force=True)


logger = structlog.get_logger()
