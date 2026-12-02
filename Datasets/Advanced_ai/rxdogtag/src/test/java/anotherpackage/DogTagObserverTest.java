/*
 * Copyright (C) 2019. Uber Technologies
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
package anotherpackage;

import static anotherpackage.DogTagTestUtil.getPreviousLineNumber;
import static com.google.common.truth.Truth.assertThat;
import static org.junit.Assert.fail;

import io.reactivex.rxjava3.core.Completable;
import io.reactivex.rxjava3.core.Flowable;
import io.reactivex.rxjava3.core.Maybe;
import io.reactivex.rxjava3.core.Observable;
import io.reactivex.rxjava3.core.Observer;
import io.reactivex.rxjava3.core.Single;
import io.reactivex.rxjava3.disposables.Disposable;
import io.reactivex.rxjava3.exceptions.CompositeException;
import io.reactivex.rxjava3.exceptions.OnErrorNotImplementedException;
import io.reactivex.rxjava3.observers.TestObserver;
import io.reactivex.rxjava3.subjects.PublishSubject;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.After;
import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import rxdogtag2.RxDogTag;
import rxdogtag2.RxDogTagErrorReceiver;
import rxdogtag2.RxDogTagTaggedExceptionReceiver;

/**
 * NOTE: These tests are a little odd. There are two conditions for them running correctly because
 * they verify via inspecting stacktraces. 1. the throwError() method MUST calculate the line number
 * immediately after subscribe (on the next line). 2. it must not be in the rxdogtag2 package
 * because that is filtered out in stacktrace inspection.
 */
public class DogTagObserverTest implements DogTagTest {

  @Rule public RxErrorsRule errorsRule = new RxErrorsRule();

  @Before
  public void setUp() {
    RxDogTag.install();
  }

  @After
  public void tearDown() {
    RxDogTag.reset();
  }

  @Test
  public void testObservable() {
    Exception originalException = new RuntimeException("Blah");
    assertRewrittenStacktrace(subscribeError(Observable.error(originalException)), originalException);
  }

  @Test
  public void testFlowable() {
    Exception originalException = new RuntimeException("Blah");
    assertRewrittenStacktrace(subscribeError(Flowable.error(originalException)), originalException);
  }

  @Test
  public void testSingle() {
    Exception originalException = new RuntimeException("Blah");
    assertRewrittenStacktrace(subscribeError(Single.error(originalException)), originalException);
  }

  @Test
  public void testMaybe() {
    Exception originalException = new RuntimeException("Blah");
    assertRewrittenStacktrace(subscribeError(Maybe.error(originalException)), originalException);
  }

  @Test
  public void testCompletable() {
    Exception originalException = new RuntimeException("Blah");
    assertRewrittenStacktrace(subscribeError(Completable.error(originalException)), originalException);
  }

  @Test
  public void noConstructor_generatesStringFromStackElement_anonymous() {
    Exception illegalStateException = new IllegalStateException("illegal state exception");
    assertRewrittenStacktrace(
        throwError(new EmptyObserver<Integer>() {}, illegalStateException), illegalStateException);
  }

  @Test
  public void noConstructor_generatesStringFromStackElement_instance() {
    Exception illegalStateException = new IllegalStateException("illegal state exception");
    Observer<Integer> observer = new EmptyObserver<Integer>() {};
    assertRewrittenStacktrace(throwError(observer, illegalStateException), illegalStateException);
  }

  @Test
  public void noConstructor_generatesStringFromStackElement_subclass() {
    Exception illegalStateException = new IllegalStateException("illegal state exception");
    Another observer = new Another();
    assertRewrittenStacktrace(throwError(observer, illegalStateException), illegalStateException);
  }

  @Test
  public void observerWithErrorHandling_ignoredByRxDogTag() {
    Exception illegalStateException = new IllegalStateException("illegal state exception");
    // Test observer which custom error handling.
    TestObserver<Object> testObserver = Observable.error(illegalStateException).test();
    // No errors intercepted by RxDogTag.
    errorsRule.assertNoErrors();

    testObserver.assertError(
        (error) -> {
          assertThat(error).isNotInstanceOf(OnErrorNotImplementedException.class);
          assertThat(error).hasMessageThat().isEqualTo(illegalStateException.getMessage());
          assertThat(error.getStackTrace()).isNotEmpty();
          return true;
        });
  }

  @Test
  public void nullOriginErrorMessage_replacedWithEmptyString() {
    Exception illegalStateException = new IllegalStateException();
    int errorLineNumber = subscribeError(Observable.error(illegalStateException));

    Throwable caughtException = errorsRule.take();
    assertThat(caughtException).isInstanceOf(OnErrorNotImplementedException.class);
    // Original error message was null. Now replaced by empty string
    assertThat(caughtException).hasMessageThat().isNotEqualTo(illegalStateException.getMessage());
    assertThat(caughtException).hasMessageThat().isEqualTo("");

    assertThat(caughtException.getStackTrace()).isEmpty();
    Throwable cause = caughtException.getCause();
    assertThat(cause.getStackTrace()[0].getFileName())
        .isEqualTo(getClass().getSimpleName() + ".java");
    assertThat(cause.getStackTrace()[0].getLineNumber()).isEqualTo(errorLineNumber);
    assertThat(cause.getStackTrace()[1].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
    assertThat(cause.getStackTrace()[2].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_TRACE_HEADER);
  }

  @Test
  public void compositeException() {
    IllegalStateException originalException = new IllegalStateException("Initial exception");
    RuntimeException secondException = new RuntimeException("Resulting exception");

    CompositeException compositeException = new CompositeException(originalException, secondException);
    int errorLineNumber = subscribeError(Observable.error(compositeException));

    assertRewrittenStacktrace(errorLineNumber, compositeException);
  }

  @Test
  public void mangledCompositeException() {
    Observable<Integer> observable =
        Observable.concatDelayError(
            withError(
                Observable.just(
                    withError(
                        withError(Observable.just(1), new RuntimeException("1")),
                        new RuntimeException("2"))),
                new RuntimeException("3")));

    int errorLineNumber = subscribeError(observable);
    Throwable caughtException = errorsRule.take();
    assertThat(caughtException).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(caughtException).hasMessageThat().isEqualTo("2 exceptions occurred. "); // For composite exception
    assertThat(caughtException.getStackTrace()).isEmpty();
    Throwable cause = caughtException.getCause();
    assertThat(cause.getStackTrace()[0].getFileName())
        .isEqualTo(getClass().getSimpleName() + ".java");
    assertThat(cause.getStackTrace()[0].getLineNumber()).isEqualTo(errorLineNumber);
    assertThat(cause.getStackTrace()[1].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
    assertThat(cause.getStackTrace()[2].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_TRACE_HEADER);
  }

  @Test
  public void errorReceiver_noGuards() {
    RxDogTag.reset();
    RxDogTag.builder().guardObserverCallbacks(false).install();
    AtomicReference<Throwable> onErrorReference = new AtomicReference<>();
    TestErrorReceiver<Integer> observer =
        new TestErrorReceiver<Integer>() {
          @Override
          public void onError(Throwable caughtException) {
            onErrorReference.compareAndSet(null, caughtException);
          }

          @Override
          public void onSubscribe(Disposable d) {}

          @Override
          public void onNext(Integer integer) {}

          @Override
          public void onComplete() {}
        };
    Exception originalException = new RuntimeException("Blah");
    Observable.<Integer>error(originalException).subscribe(observer);
    Throwable onErrorNotImplementedException = onErrorReference.get();
    assertThat(onErrorNotImplementedException).isSameInstanceAs(originalException);
  }

  @Test
  public void errorReceiver_withGuard_noException() {
    RxDogTag.reset();
    RxDogTag.builder().guardObserverCallbacks(true).install();
    AtomicReference<Throwable> onErrorReference = new AtomicReference<>();
    TestErrorReceiver<Integer> observer =
        new TestErrorReceiver<Integer>() {
          @Override
          public void onError(Throwable caughtException) {
            onErrorReference.compareAndSet(null, caughtException);
          }

          @Override
          public void onSubscribe(Disposable d) {}

          @Override
          public void onNext(Integer integer) {}

          @Override
          public void onComplete() {}
        };
    Exception originalException = new RuntimeException("Blah");
    Observable.<Integer>error(originalException).subscribe(observer);
    Throwable onErrorNotImplementedException = onErrorReference.get();
    assertThat(onErrorNotImplementedException).isSameInstanceAs(originalException);
  }

  @Test
  public void errorReceiver_withGuard_withException() {
    RxDogTag.reset();
    RxDogTag.builder().guardObserverCallbacks(true).install();
    AtomicReference<Throwable> onErrorThrownReference = new AtomicReference<>();
    TestErrorReceiver<Integer> observer =
        new TestErrorReceiver<Integer>() {
          @Override
          public void onError(Throwable caughtException) {
            RuntimeException wrappedException = new RuntimeException(caughtException);
            onErrorThrownReference.compareAndSet(null, wrappedException);
            throw wrappedException;
          }

          @Override
          public void onSubscribe(Disposable d) {}

          @Override
          public void onNext(Integer integer) {}

          @Override
          public void onComplete() {}
        };
    Exception originalException = new RuntimeException("Blah");
    PublishSubject<Integer> publishSubject = PublishSubject.create();
    // Can't do this one synchronously because it will fail in subscribe();
    publishSubject.subscribe(observer);
    int errorLineNumber = getPreviousLineNumber();
    publishSubject.onError(originalException);
    Throwable onErrorNotImplementedException = errorsRule.take();
    Throwable capturedException = onErrorThrownReference.get();
    if (capturedException == null) {
      // Partially more descriptive error message, partially to make NullAway happy since it doesn't
      // speak truth's isNotNull() assertions
      fail("capturedException was null! This means the observer's onError was never called");
      return;
    }
    assertThat(capturedException).hasCauseThat().isSameInstanceAs(originalException);
    assertThat(onErrorNotImplementedException).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(onErrorNotImplementedException).hasCauseThat().isSameInstanceAs(capturedException);
    // The originalException cause was put in this
    assertThat(onErrorNotImplementedException).hasMessageThat().contains("java.lang.RuntimeException: Blah");

    // Slightly duplicated, but this is a special delegates case for onError
    Throwable cause = onErrorNotImplementedException.getCause();
    assertThat(cause).isNotNull();
    assertThat(cause.getStackTrace()[0].getFileName())
        .isEqualTo(getClass().getSimpleName() + ".java");
    assertThat(cause.getStackTrace()[0].getLineNumber()).isEqualTo(errorLineNumber);
    assertThat(cause.getStackTrace()[1].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
    assertThat(cause.getStackTrace()[2].getClassName())
        .isEqualTo(String.format(Locale.US, RxDogTag.STACK_ELEMENT_SOURCE_DELEGATE, "onError"));
    assertThat(cause.getStackTrace()[3].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_TRACE_HEADER);
  }

  @Test
  public void taggedErrorReceiver() {
    AtomicReference<Throwable> onErrorReference = new AtomicReference<>();
    TestTaggedErrorReceiver<Integer> observer =
        new TestTaggedErrorReceiver<Integer>() {
          @Override
          public void onError(Throwable caughtException) {
            onErrorReference.compareAndSet(null, caughtException);
          }

          @Override
          public void onSubscribe(Disposable d) {}

          @Override
          public void onNext(Integer integer) {}

          @Override
          public void onComplete() {}
        };
    Exception originalException = new RuntimeException("Blah");
    Observable.<Integer>error(originalException).subscribe(observer);
    int errorLineNumber = getPreviousLineNumber();
    Throwable onErrorNotImplementedException = onErrorReference.get();
    if (onErrorNotImplementedException == null) {
      fail("No exception onErrorNotImplementedException!");
    } else {
      assertRewrittenStacktrace(errorLineNumber, originalException, onErrorNotImplementedException);
    }
  }

  private interface TestTaggedErrorReceiver<T>
      extends RxDogTagTaggedExceptionReceiver, Observer<T> {}

  private interface TestErrorReceiver<T> extends RxDogTagErrorReceiver, Observer<T> {}

  /** This tests that the originalException stacktrace was rewritten with the relevant source information. */
  private void assertRewrittenStacktrace(int errorLineNumber, Throwable originalException) {
    Throwable caughtException = errorsRule.take();
    assertRewrittenStacktrace(errorLineNumber, originalException, caughtException);
  }
  /** This tests that the originalException stacktrace was rewritten with the relevant source information. */
  private void assertRewrittenStacktrace(
      int errorLineNumber, Throwable originalException, Throwable onErrorNotImplementedException) {
    assertThat(onErrorNotImplementedException).isInstanceOf(OnErrorNotImplementedException.class);
    assertThat(onErrorNotImplementedException).hasMessageThat().isEqualTo(originalException.getMessage());
    assertThat(onErrorNotImplementedException.getStackTrace()).isEmpty();
    Throwable cause = onErrorNotImplementedException.getCause();
    assertThat(cause.getStackTrace()[0].getFileName())
        .isEqualTo(getClass().getSimpleName() + ".java");
    assertThat(cause.getStackTrace()[0].getLineNumber()).isEqualTo(errorLineNumber);
    assertThat(cause.getStackTrace()[1].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_SOURCE_HEADER);
    assertThat(cause.getStackTrace()[2].getClassName())
        .isEqualTo(RxDogTag.STACK_ELEMENT_TRACE_HEADER);
  }

  private static int subscribeError(Completable completable) {
    completable.subscribe();
    return getPreviousLineNumber();
  }

  private static <T> int subscribeError(Observable<T> observable) {
    observable.subscribe();
    return getPreviousLineNumber();
  }

  private static <T> int subscribeError(Maybe<T> maybe) {
    maybe.subscribe();
    return getPreviousLineNumber();
  }

  private static <T> int subscribeError(Single<T> single) {
    single.subscribe();
    return getPreviousLineNumber();
  }

  private static <T> int subscribeError(Flowable<T> flowable) {
    flowable.subscribe();
    return getPreviousLineNumber();
  }

  private static <T> int throwError(Observer<T> observer, Exception error) {
    Observable.<T>defer(() -> Observable.error(error)).subscribe(observer);
    return getPreviousLineNumber();
  }

  private static <T> Observable<T> withError(Observable<T> source, Exception exception) {
    return source.concatWith(Observable.error(exception));
  }

  private static class Another extends EmptyObserver<Object> {

    @Override
    public void onNext(Object unit) {}
  }
}
